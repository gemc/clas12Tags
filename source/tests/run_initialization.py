"""Check offline version queries and weighted-run fallback using GEMC's normal CCDB configuration."""

import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


gemc = Path(sys.argv[1]).resolve()
if sys.argv[2] == "version":
    env = dict(os.environ, CCDB_CONNECTION="disabled://")
    for flag in ("-v", "--v", "-version", "--version"):
        assert subprocess.check_output([gemc, flag], env=env) == b"7.0\n"
    assert b"Runtime paths" in subprocess.check_output([gemc, "--version-info"], env=env)
    sys.exit(0)

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    card = work / "rtpc.gcard"
    card.write_text("""<gcard>
    <detector name="experiments/clas12/rtpc/rtpc" factory="TEXT" variation="original"/>
    <option name="BEAM_P" value="proton, 1.0*GeV, 90*deg, 10*deg"/>
    <option name="PHYSICS" value="STD + FTFP_BERT"/>
</gcard>
""")
    # One macro event consumes the single weighted event. The next event must use RUNNO.
    (work / "extra.mac").write_text("/run/beamOn 1\n")
    (work / "weights").write_text("11 1\n")
    args = [gemc, card, "-USE_GUI=0", "-RANDOM=8241", "-N=1", "-RUNNO=12231",
            "-RUN_WEIGHTS=weights", "-EXEC_MACRO=extra.mac"]
    log = subprocess.check_output(args + ["-OUTPUT=txt,events.txt"], cwd=work, text=True)
    events = (work / "events.txt").read_text()
    assert re.findall(r"runNo:\s+(\d+)", events) == ["11", "12231"]
    assert len(re.findall(r"\(1702, 3\) component:\s+-?\d+", events)) == 2
    timestamp = re.search(r"DIGITIZATION_TIMESTAMP = (\d{4}(?:-\d{2}){5})", log).group(1)
    assert timestamp in events
    for run in (11, 12231):
        assert f"rtpc startup: /calibration/rtpc/time_parms:{run}:default:{timestamp}" in log

    # The two runs share the RTPC assignment in the 2022 snapshot.
    (work / "weights").write_text("12232 1\n")
    cutoff = "2022-12-31-23-59-59"
    subprocess.run(args + [f"-DIGITIZATION_TIMESTAMP={cutoff}", "-OUTPUT=hipo,events.hipo",
                           "-RFSETUP=clas12_ccdb"],
                   cwd=work, check=True, stdout=subprocess.DEVNULL)
    reader = Path(sys.argv[3]).resolve()
    report = subprocess.check_output([reader, work / "events.hipo", "2", "0"], text=True)
    assert f"option DIGITIZATION_TIMESTAMP: {cutoff}" in report
    assert "option DIGITIZATION_VARIATION: default" in report
    assert "calibration rtpc" in report and "/calibration/rtpc/time_parms=" in report
    assert "run 12231 shares constants with run 12232" in report
    assert "calibration raster" in report and "calibration rf" in report

    subprocess.run(args + ["-OUTPUT=hipo,rf.hipo", "-RFSETUP=clas12_ccdb",
                           "-LUMI_EVENT=0, 1000*ns, 2*ns, 0*ns"],
                   cwd=work, check=True, stdout=subprocess.DEVNULL)
    subprocess.check_output([reader, work / "rf.hipo", "2", "2"])

    result = subprocess.run(args + ["-DIGITIZATION_TIMESTAMP=1990-01-01", "-OUTPUT=txt,invalid.txt"],
                            cwd=work, capture_output=True, text=True)
    assert result.returncode == 1 and "rtpc startup failed:" in result.stderr, result.stderr
    assert not (work / "invalid.txt").exists()
