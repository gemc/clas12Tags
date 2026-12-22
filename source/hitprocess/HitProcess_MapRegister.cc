// gemc headers
#include "HitProcess.h"
#include "HitProcess_MapRegister.h"
#include "flux_hitprocess.h"         ///< flux hit process common to all
#include "mirror_hitprocess.h"       ///< mirror hit process common to all
#include "counter_hitprocess.h"      ///< counter hit process common to all

// CLAS12
#include "clas12/alert/atof_hitprocess.h"       ///< Alert TOF
#include "clas12/alert/ahdc_hitprocess.h"       ///< Alert Drift Chamber
#include "clas12/band_hitprocess.h"		         ///< BAND
#include "clas12/svt/bst_hitprocess.h"          ///< Barrel Silicon Tracker (bst)
#include "clas12/cnd_hitprocess.h"              ///< Central Neutron Detector
#include "clas12/ctof_hitprocess.h"             ///< Central TOF
#include "clas12/dc_hitprocess.h"               ///< Drift Chambers
#include "clas12/ecal_hitprocess.h"             ///< PCAL and Forward Electromagnetic Calorimeter EC
#include "clas12/ftof_hitprocess.h"             ///< Forward TOF
#include "clas12/ft_cal_hitprocess.h"           ///< Forward Tagger Calorimeter
#include "clas12/ft_hodo_hitprocess.h"          ///< Forward Tagger Hodoscope
#include "clas12/micromegas/ftm_hitprocess.h"   ///< Forward Tagger Micromegas
#include "clas12/htcc_hitprocess.h"             ///< High Threshold Cherenkov Counter
#include "clas12/ltcc_hitprocess.h"             ///< Low Threshold Cherenkov Counter
#include "clas12/micromegas/FMT_hitprocess.h"   ///< forward micromegas
#include "clas12/micromegas/BMT_hitprocess.h"   ///< barrel micromegas
#include "clas12/mucal_hitprocess.h"           ///< mucal Calorimeter
#include "clas12/rich_hitprocess.h"             ///< Pre-shower calorimeter
#include "clas12/rtpc_hitprocess.h"             ///< Radial Time Projection Chamber (RTPC)
#include "clas12/mpgd/urwt_hitprocess.h"    	///< urwt detector urwt
#include "clas12/mpgd/muvt_hitprocess.h"    	///< muvt detector muvt
#include "clas12/murt/murt_hitprocess.h"    	///< murt detector murt
#include "clas12/recoil/recoil_hitprocess.h"    ///< RGH recoil detector
#include "clas12/recoil_tof/recoil_tof_hitprocess.h"    ///< RGH recoil TOF detector

// Beam Dump eXperiment
#include "bdx/cormo_hitprocess.h"               ///< Cormorino detector
#include "bdx/veto_hitprocess.h"                ///< Cormorino vetos
#include "bdx/crs_hitprocess.h"                ///< Cormorino vetos

// APrime
#include "HPS/ECAL_hitprocess.h"       ///< Calorimeter Crystals
#include "HPS/SVT_hitprocess.h"        ///< Silicon Vertex Trackers.
#include "HPS/muon_hodo_hitprocess.h"  ///< HPS Muon Hodoscopes

// Cebaf
#include "injector/bubble_hitprocess.h"       ///< Calorimeter Crystals

// eic
#include "eic/eic_compton_hitprocess.h"
#include "eic/eic_dirc_hitprocess.h"
#include "eic/eic_ec_hitprocess.h"
#include "eic/eic_preshower_hitprocess.h"
#include "eic/eic_rich_hitprocess.h"

map<string, HitProcess_Factory> HitProcess_Map(string experiments)
{
	
	map<string, HitProcess_Factory> hitMap;
	
	stringstream exps(experiments);
	string EXP;
	
	cout << endl;
	while(!exps.eof())
	{
		exps >> EXP;
		cout << "  >> Registering experiment \"" << EXP << "\" hit processes " << endl;
		
		// flux, mirror, counter are independent of experiment
		hitMap["flux"]    = &flux_HitProcess::createHitClass;
		hitMap["mirror"]  = &mirror_HitProcess::createHitClass;
		hitMap["counter"] = &counter_HitProcess::createHitClass;
		
		// CLAS12
		if(EXP == "clas12") {
			hitMap["atof"]   = {&atof_HitProcess::createHitClass, &atof_HitProcess::prepareRuns};
			hitMap["ahdc"]    = {&ahdc_HitProcess::createHitClass, &ahdc_HitProcess::prepareRuns};
			hitMap["band"]	     = {&band_HitProcess::createHitClass, &band_HitProcess::prepareRuns};
			hitMap["bmt"]       = {&BMT_HitProcess::createHitClass, &BMT_HitProcess::prepareRuns};
			hitMap["fmt"]       = {&FMT_HitProcess::createHitClass, &FMT_HitProcess::prepareRuns};
			hitMap["ftm"]       = {&ftm_HitProcess::createHitClass, &ftm_HitProcess::prepareRuns};
			hitMap["bst"]       = {&bst_HitProcess::createHitClass, &bst_HitProcess::prepareRuns};
			hitMap["cnd"]       = {&cnd_HitProcess::createHitClass, &cnd_HitProcess::prepareRuns};
			hitMap["ctof"]      = {&ctof_HitProcess::createHitClass, &ctof_HitProcess::prepareRuns};
			hitMap["dc"]        = {&dc_HitProcess::createHitClass, &dc_HitProcess::prepareRuns};
			hitMap["ecal"]      = {&ecal_HitProcess::createHitClass, &ecal_HitProcess::prepareRuns};
			hitMap["ftof"]      = {&ftof_HitProcess::createHitClass, &ftof_HitProcess::prepareRuns};
			hitMap["ft_cal"]    = {&ft_cal_HitProcess::createHitClass, &ft_cal_HitProcess::prepareRuns};
			hitMap["ft_hodo"]   = {&ft_hodo_HitProcess::createHitClass, &ft_hodo_HitProcess::prepareRuns};
			hitMap["ft_trk"]    = {&ftm_HitProcess::createHitClass, &ftm_HitProcess::prepareRuns};
			hitMap["htcc"]      = {&htcc_HitProcess::createHitClass, &htcc_HitProcess::prepareRuns};
			hitMap["ltcc"]      = {&ltcc_HitProcess::createHitClass, &ltcc_HitProcess::prepareRuns};
			hitMap["rich"]      = {&rich_HitProcess::createHitClass, &rich_HitProcess::prepareRuns};
			hitMap["rtpc"]      = {&rtpc_HitProcess::createHitClass, &rtpc_HitProcess::prepareRuns};
			hitMap["urwt"]      = {&urwt_HitProcess::createHitClass, &urwt_HitProcess::prepareRuns};
			hitMap["mucal"]     = {&mucal_HitProcess::createHitClass, &mucal_HitProcess::prepareRuns};
			hitMap["muvt"]      = {&muvt_HitProcess::createHitClass, &muvt_HitProcess::prepareRuns};
			hitMap["murt"]      = {&murt_HitProcess::createHitClass, &murt_HitProcess::prepareRuns};
			hitMap["recoil"]    = {&recoil_HitProcess::createHitClass, &recoil_HitProcess::prepareRuns};
			hitMap["recoil_tof"]    = {&recoil_tof_HitProcess::createHitClass, &recoil_tof_HitProcess::prepareRuns};
		} else if(EXP == "HPS") {
			// Aprime
			hitMap["SVT"]        = &SVT_HitProcess::createHitClass;
			hitMap["ECAL"]       = &ECAL_HitProcess::createHitClass;
			hitMap["muon_hodo"]  = &muon_hodo_HitProcess::createHitClass;
		} else if( EXP == "eic" ) {
			// EIC
			hitMap["eic_dirc"]      = &eic_dirc_HitProcess::createHitClass;
			hitMap["eic_ec"]        = &eic_ec_HitProcess::createHitClass;
			hitMap["eic_preshower"] = &eic_preshower_HitProcess::createHitClass;
			hitMap["eic_rich"]      = &eic_rich_HitProcess::createHitClass;
			hitMap["eic_compton"]   = &eic_compton_HitProcess::createHitClass;
		}
		else if( EXP == "BDX" ) {
			hitMap["cormo"]      = &cormo_HitProcess::createHitClass;
			hitMap["veto"]       = &veto_HitProcess::createHitClass;
			hitMap["crs"]        = &crs_HitProcess::createHitClass;
		}
		else if( EXP == "injector" ) {
			hitMap["bubble"]     = &bubble_HitProcess::createHitClass;
		}
		
	}
	
	cout << endl;
	return hitMap;
	
}
