#ifndef HTCC_HITPROCESS_H
#define HTCC_HITPROCESS_H 1

// gemc headers
#include "HitProcess.h"

// constants to be used in the digitization routine
class htccConstants
{
public:
	
	// database
	string date;
	
	// Constants below are self explanatory
	static const int nsect = 6;
	static const int nhalfes = 2;
	static const int nring = 4;
	
	// translation table
	TranslationTable TT;
	
	// add constants here
	// status:                                                                                                                                                          
	//      0 - fully functioning                                                                                                                                       
	//      1 - noADC                                                                                                                                                   
	//      2 - noTDC                                                                                                                                                   
	//      3 - noADC, noTDC (PMT is dead)                                                                                                                              
	//      5 - any other reconstruction problem                                                                                                                        
	vector<int> status[6][2];
	
	// veff: time shift
	vector<double> tshift[6][2];

	// ring time shift
	vector<double> rshift;
        
	// nephe to ADC conversion factors
	vector<double> gain[6][2];

	// gain to match data yield to MC
	vector<double> mc_gain[6][2];	
	
	// smearing factor to match data yield to MC
	vector<double> mc_smear[6][2];
	
	// ======== FADC Pedestals and sigmas ===========
	// These pedestals (and sigmas) for each channel
	// are initialized during run preparation.
	double pedestal[nsect][nhalfes][nring] = {};
	double pedestal_sigm[nsect][nhalfes][nring] = {};

    // tdcs conversion factor
    double tdc_conv[nsect][nhalfes][nring] = {};

    // voltage signal parameters for the Pulse shape function
	double vpar[4];
	
};



// Class definition
class htcc_HitProcess : public PreparedHitProcess<htcc_HitProcess, htccConstants>
{
public:
	static htccConstants loadConstants(int, const goptions&, CalibrationReport&);
	
	~htcc_HitProcess(){;}
	
	// - integrateDgt: returns digitized information integrated over the hit
	map<string, double> integrateDgt(MHit*, int);
	
	// - multiDgt: returns multiple digitized information / hit
	map< string, vector <int> > multiDgt(MHit*, int); 
	
	// - charge: returns charge/time digitized information / step
	virtual map< int, vector <double> > chargeTime(MHit*, int);
	
	// - voltage: returns a voltage value for a given time. The input are charge value, time
	virtual double voltage(double, double, double);
	
	// The pure virtual method processID returns a (new) identifier
	// containing hit sharing information
	vector<identifier> processID(vector<identifier>, G4Step*, detector);
	
	// creates the HitProcess
	static HitProcess *createHitClass() {return new htcc_HitProcess;}
	
private:
	
	
	
	// - electronicNoise: returns a vector of hits generated / by electronics.
	vector<MHit*> electronicNoise();
	
	double fadc_precision = 0.0625;  // 62 picoseconds resolution
	double convert_to_precision(double time) {
		return (int( time / fadc_precision ) * fadc_precision);
	}
	

};

#endif
