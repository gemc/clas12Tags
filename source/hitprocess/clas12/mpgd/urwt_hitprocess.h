#ifndef urwt_HITPROCESS_H
#define urwt_HITPROCESS_H 1

// gemc headers
#include "HitProcess.h"

// geant4
// #include "G4Step.hh"

// generic strip digitizer
#include "StripDigitizer.h"
#include "StripConstants.h"

class urwt_HitProcess : public PreparedHitProcess<urwt_HitProcess, StripConstants>
{
public:
	static StripConstants loadConstants(int run, const goptions&, CalibrationReport& report);

	~urwt_HitProcess() { ; }

	// - integrateDgt: returns digitized information integrated over the hit
	map<string, double> integrateDgt(MHit *, int);

	// - multiDgt: returns multiple digitized information / hit
	map<string, vector<int>> multiDgt(MHit *, int);

	// - charge: returns charge/time digitized information / step
	virtual map<int, vector<double>> chargeTime(MHit *, int);

	// - voltage: returns a voltage value for a given time. The input are charge value, time
	virtual double voltage(double, double, double);

	// The pure virtual method processID returns a (new) identifier
	// containing hit sharing information
	vector<identifier> processID(vector<identifier>, G4Step *, detector);

	// creates the HitProcess
	static HitProcess *createHitClass() { return new urwt_HitProcess; }

private:
	// cache digitizer per layer + view
	std::unordered_map<int, StripDigitizer> digiU_byLayer;
	std::unordered_map<int, StripDigitizer> digiV_byLayer;

	// - electronicNoise: returns a vector of hits generated / by electronics.
	vector<MHit *> electronicNoise();
};

#endif
