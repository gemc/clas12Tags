# Notice: if both static and dynamic libraries are present, the dynamic library will be used
# Forcing suffix lib instead of variants like lib64
#
# These default_options replace the core.ini native file and the extra `meson setup`
# flags: with them baked in, only `--prefix` needs to be passed on the command line.
# All of these remain overridable on the command line (e.g. -Dbuildtype=debug).
project('clas12Tags', 'cpp',
        default_options : [
            'default_library=static',       # was: core.ini
            'default_both_libraries=static', # was: core.ini
            'libdir=lib',                    # forcing lib instead of lib64
            'cpp_std=c++17',                 # was: core.ini
            'prefer_static=true',            # was: core.ini
            'b_lundef=false',                # was: core.ini (no -Wl,--no-undefined)
            'b_asneeded=false',              # was: core.ini (no -Wl,--no-as-needed)
            'buildtype=release',             # was: --buildtype=release
            'b_sanitize=none',               # was: -Db_sanitize=none (also the meson default)
        ],
        version : run_command(
            'git', 'describe', '--tags', '--abbrev=0', '--always',
            check : true,
        ).stdout().strip(),
        meson_version : '>= 1.10.1'
)
project_description = (
    'GEMC (GEant Monte-Carlo) is a program based on Geant4 to simulate the passage of particles '
    + 'through matter. '
)

# additional debug options useful for profiling
if get_option('buildtype') == 'debug'
    add_project_arguments('-fno-omit-frame-pointer', language : 'cpp')
    add_project_arguments('-fno-optimize-sibling-calls', language : 'cpp')
    add_project_arguments('-O2', language : 'cpp')
endif


# init lists
############
LD = []
all_libs = []
all_includes = []
empty_dict = { 'na' : [''] }
python_exe = import('python').find_installation('python3')

subdir('meson')

# Qt's aggregate dependency contains repeated framework link arguments for its module graph. Apply it once
# at project scope; passing it through every static library would reproduce that graph for every archive.
add_project_dependencies(qt6_deps, language : 'cpp')

# Fill dictionary
#################
subdir('options')
subdir('translationTable')
subdir('gstring')
subdir('frequencySyncSignal')
subdir('utilities')
subdir('materials')
subdir('mirrors')
subdir('parameters')
subdir('detector')
subdir('generator')
subdir('sensitivity')
subdir('physics')
subdir('fields')
subdir('hitprocess')
subdir('output')
subdir('actions')
subdir('gui')


# compilation loop
foreach L : LD

    this_lib_name = L['name'] # key name must be present
    sources = L.get('sources', [''])
    headers = L.get('headers', [''])
    this_deps = L.get('dependencies', [])
    additional_includes = L.get('additional_includes', [''])
    moc_headers = L.get('moc_headers', [''])
    moc_sources = []
    qrc_sources = L.get('qrc_sources', [''])
    qrc_examples_sources = L.get('qrc_examples_sources', [''])
    qrc_compiled_sources = []
    qrc_examples_compiled_sources = []

    # Internal modules are static archives, and gemc links all of their external dependencies explicitly.
    # Retain only what is needed to compile each module so those dependencies are not propagated into the
    # final link once per archive.
    this_compile_deps = []
    foreach dep : this_deps.flatten()
        if dep.name() != qt6_deps.name()
            this_compile_deps += dep.partial_dependency(
                compile_args : true,
                includes : true,
                sources : true,
            ).as_system(dep.include_type())
        endif
    endforeach

    if not moc_headers.contains('')
        moc_sources = qt6.compile_moc(headers : moc_headers,
                                      dependencies : this_deps)
    endif

    if not sources.contains('')
        if not qrc_sources.contains('')
            qrc_compiled_sources += qt6.compile_resources(sources : qrc_sources)
        endif
        this_library = static_library(
            this_lib_name,
            sources + moc_sources + qrc_compiled_sources,
            install : true,
            dependencies : this_compile_deps,
            include_directories : all_includes + additional_includes
        )
        if not all_libs.contains(this_library)
            all_libs += this_library
        endif
    endif

    # header files
    if not headers.contains('')
        install_headers(headers)
    endif

    foreach include_dir : additional_includes
        if not all_includes.contains(include_dir)
            all_includes += include_dir
        endif
    endforeach
    if not all_includes.contains(this_lib_name) and not (sources.contains('') and headers.contains(''))
        all_includes += this_lib_name
    endif

endforeach

gemc = executable(
    'gemc',
    ['gemc.cc'],
    install : true,
    dependencies : [
        clhep_deps, geant4_deps, ogl_deps, hipo_cpp_dep, ccdb_link_dep,
        clas12_cmag_dep, assimp_dep, xercesc_deps, expat_dep,
    ],
    include_directories : all_includes,
    link_with : all_libs,
    override_options : ['b_pie=true'],
    # critical:
    build_rpath  : xerces_libdir,
    install_rpath: xerces_libdir,
)

install_subdir('../api',         install_dir: get_option('prefix'))
install_subdir('../experiments', install_dir: get_option('prefix'))
install_data('../clas12.sqlite', install_dir: get_option('prefix'))


# Gcard simulation tests
# Gcards are discovered from the filesystem at configure time, so any new gcard
# added under experiments/clas12/<det>/ is automatically included on the next
# `meson setup`.  Run a subset with: meson test --suite ec
# Run all detectors with:            meson test

gemc_run_args = [
    '-BEAM_P=e-, 4*GeV, 60*deg, 25*deg',
    '-SPREAD_P=0*GeV, 40*deg, 180*deg',
    # source/build/gemc finds repository data from its executable, while maps are installed under prefix.
    '-FIELD_DIR=' + fields_dir,
    '-USE_GUI=0',
    '-N=100',
    '-PRINT_EVENT=10',
]

gcard_scan_script = '''
import os, sys
d = sys.argv[1]
for f in sorted(os.listdir(d)):
    if f.endswith(".gcard") and "sqlite" not in f:
        print(f)
'''

foreach det : [
    'ec', 'pcal', 'dc', 'ftof', 'ctof', 'cnd', 'bst', 'htcc',
    'micromegas', 'ltcc', 'rich', 'ft', 'beamline', 'magnets', 'targets',
]
    # Resolve to a clean absolute path (no '..' components) so meson passes
    # a valid workdir to the test runner on all platforms.
    test_det_dir = run_command(
        python_exe, '-c',
        'import os, sys; print(os.path.realpath(sys.argv[1]))',
        join_paths(meson.project_source_root(), '..', 'experiments', 'clas12', det),
        check: true,
    ).stdout().strip()
    gcard_result = run_command(
        python_exe, '-c',
        gcard_scan_script,
        test_det_dir,
        check: true,
    )
    foreach gcard : gcard_result.stdout().strip().split('\n')
        if gcard != ''
            test(
                det + '_' + gcard.replace('.gcard', ''),
                gemc,
                args    : gemc_run_args + [join_paths(test_det_dir, gcard)],
                workdir : test_det_dir,
                suite   : [det, 'clas12'],
                timeout : 600,
            )
        endif
    endforeach
endforeach

conditions_reader = executable('hipo_conditions', 'tests/hipo_conditions.cc',
                               dependencies: hipo_cpp_dep, build_by_default: false)
foreach mode : ['version', 'weighted']
    test('run_initialization_' + mode, python_exe,
         args: [files('tests/run_initialization.py'), gemc, mode, conditions_reader],
         suite: 'initialization', timeout: 120)
endforeach
