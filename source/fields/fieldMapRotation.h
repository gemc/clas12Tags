#ifndef FIELD_MAP_ROTATION_H
#define FIELD_MAP_ROTATION_H

namespace fieldmap {

struct AxisRotation {
	double angle, sine, cosine;
};

// The field vector rotates X, Y, then Z. Undo those rotations in reverse order.
inline void rotatePointToMap(double point[3], AxisRotation x, AxisRotation y, AxisRotation z) {
	if (z.angle != 0) {
		const double px = point[0] * z.cosine - point[1] * z.sine;
		const double py = point[0] * z.sine + point[1] * z.cosine;
		point[0] = px;
		point[1] = py;
	}
	if (y.angle != 0) {
		const double px =  point[0] * y.cosine + point[2] * y.sine;
		const double pz = -point[0] * y.sine   + point[2] * y.cosine;
		point[0] = px;
		point[2] = pz;
	}
	if (x.angle != 0) {
		const double py = point[1] * x.cosine - point[2] * x.sine;
		const double pz = point[1] * x.sine   + point[2] * x.cosine;
		point[1] = py;
		point[2] = pz;
	}
}

}

#endif
