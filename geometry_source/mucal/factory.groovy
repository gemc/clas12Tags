//============================================================
// This script prints volumes for FTOF detector
//============================================================
import org.jlab.geom.base.*;
import org.jlab.clasrec.utils.*;
import org.jlab.detector.geant4.v2.*;
import org.jlab.detector.units.SystemOfUnits.Length;
import org.jlab.detector.base.DetectorType;
import org.jlab.detector.base.GeometryFactory;

import GeoArgParse
def variation = GeoArgParse.getVariation(args);
def runNumber = GeoArgParse.getRunNumber(args);

ConstantProvider cp = GeometryFactory.getConstants(DetectorType.MUCAL, 11, "default");

// ConstantProvider cp = GeometryFactory.getConstants(DetectorType.MUCAL, runNumber, variation);

// outer theta cut (deg) for each variation; any other variation uses the default 30 deg
def thetaCuts = ["default": 30.0, "15deg": 15.0];
double thetaCut = thetaCuts.get(variation, MUCALGeant4Factory.DEFAULT_THETA_CUT_DEG);

MUCALGeant4Factory factory = new MUCALGeant4Factory(null, thetaCut);

def outFile = new File("mucal__volumes_"+variation+".txt");
outFile.newWriter().withWriter { w ->
	w<<factory;
}

def axisName = ["x", "y", "z"];
def parFile = new File("mucal__parameters_"+variation+".txt");
def writer=parFile.newWriter();


for(volume in factory.getMother().getChildren()) {
  if(volume.getName() == "mucal") {
	writer<<sprintf("%s | %d | %s | %s | %s | %s | %s | %s | %s | %s\n",
		"mucal.ncounters",											//ncounters
		volume.getChildren().findAll{it.isSensitive()}.size(),									//parameter value
		"na",														//units
		"number of crystals in mucal",								//description
		factory.getProperty("author"),								//author names
		factory.getProperty("email"),								//emails
		factory.getProperty("something"),							//document name
		factory.getProperty("something"),							//var name in document
		factory.getProperty("something"),							//document author
		factory.getProperty("date")									//date
	);
  }
}


//loop over the daughters of the world volume (mucal mother)
for(volume in factory.getMother().getChildren()){
	for(int idim = 0; idim < volume.getDimensions().size(); idim++){
		writer<<sprintf("%s | %.3f | %s | %s | %s | %s | %s | %s | %s | %s\n",
			volume.getName()+".dimension"+idim,			//dimension0, 1, 2, 3 etc.
			volume.getDimensions().get(idim).value,		//parameter value
			volume.getDimensions().get(idim).unit,		//units
			"dimension " + idim,						//description of parameter (dimension)
			factory.getProperty("author"),				//author names
			factory.getProperty("email"),				//emails
			factory.getProperty("something"),			//document name
			factory.getProperty("something"),			//var name in document
			factory.getProperty("something"),			//document author
			factory.getProperty("date")					//date
		);
	}

	//loop over axes for position X, Y, Z print
	double[] pos = [volume.getLocalPosition().x, volume.getLocalPosition().y, volume.getLocalPosition().z];
	for(int iaxis=0; iaxis<3; iaxis++){
		writer<<sprintf("%s | %.3f | %s | %s | %s | %s | %s | %s | %s | %s\n",
			volume.getName()+".position"+axisName[iaxis],	//name of volume+position+axisname
			pos[iaxis],										//parameter value
			Length.unit(),									//units
			"position along " + axisName[iaxis] + " axis",	//description of parameter (position)
			factory.getProperty("author"),					//author names
			factory.getProperty("email"),					//emails
			factory.getProperty("something"),				//document name
			factory.getProperty("something"),				//var name in document
			factory.getProperty("something"),				//document author
			factory.getProperty("date")						//date
		);
	}


	//print rotation for each axis
	for(int iaxis=0; iaxis<3; iaxis++){
		axisLabel = volume.getLocalRotationOrder().charAt(iaxis);	//axis label taken from sequence

		writer<<sprintf("%s | %.3f | %s | %s | %s | %s | %s | %s | %s | %s\n",
			volume.getName()+".rotation"+axisLabel,			//name of volume+rotation+axisname
			volume.getLocalRotation()[iaxis],				//parameter value
			"rad",									 		//units
			"rotation along " + axisLabel + " axis",		//description of parameter (rotation)
			factory.getProperty("author"),					//author names
			factory.getProperty("email"),					//emails
			factory.getProperty("something"),				//document name
			factory.getProperty("something"),				//var name in document
			factory.getProperty("something"),				//document author
			factory.getProperty("date")						//date
		);
	}
}

writer.close();
