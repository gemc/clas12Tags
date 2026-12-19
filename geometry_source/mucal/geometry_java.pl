package coatjava;

use strict;
use warnings;

use geometry;

# volumes.pl returns the array of hashes (6 hashes)
# number of entries in each hash is equal to the number of volumes (all mothers+all daughters)
# keys of hashes consist of volume names (constructed in COATJAVA FTOF factory)
# e.g. per each volume with 'volumeName':
# mothers['volumeName'] = 'name of mothervolume'
# positions['volumeName'] = 'x y z'
# rotations['volumeName'] = 'rotationOrder: angleX angleY angleZ' (e.g. 'xyz: 90*deg 90*deg 90*deg')
# types['volumeName'] = 'name of volumeType (Trd, Box etc.)'
# dimensions['volumeName'] = 'dimensions of volume (e.g. 3 values for Box, 5 values for Trd etc.'
# ids['volumeName'] = 'idX# idY#'
my ($mothers, $positions, $rotations, $types, $dimensions, $ids);

sub makeMUCAL {

    ($mothers, $positions, $rotations, $types, $dimensions, $ids) = @main::volumes;

    build_mother();
    build_shield();
    build_crystals();
}

# mother volume
sub build_mother {
    my %detector = init_det();
    my $vname = "mucal";
    if(($mothers->{$vname} // "") eq "root"){
        $detector{"name"} = $vname;
        $detector{"mother"} = $mothers->{$vname};
        $detector{"pos"} = $positions->{$vname};
        $detector{"rotation"} = $rotations->{$vname};
        $detector{"type"} = $types->{$vname};
        $detector{"dimensions"} = $dimensions->{$vname};

        $detector{"description"} = "muCLAS12 Calorimeter";
        $detector{"color"} = "555599";
        $detector{"material"} = "G4_AIR";
        $detector{"mfield"} = "no";
        $detector{"ncopy"} = "1";
        $detector{"visible"} = 0;
        $detector{"style"} = 0;
        print_det(\%main::configuration, \%detector);
    }
}

# shield around the calorimeter
sub build_shield {
    my %detector = init_det();
    my $vname = "mucal_shield";
    if(($mothers->{$vname} // "") eq "root"){
        $detector{"name"} = $vname;
        $detector{"mother"} = $mothers->{$vname};
        $detector{"pos"} = $positions->{$vname};
        $detector{"rotation"} = $rotations->{$vname};
        $detector{"type"} = $types->{$vname};
        $detector{"dimensions"} = $dimensions->{$vname};

        $detector{"description"} = "MuCal Shield";
        $detector{"color"} = "555599";
        $detector{"material"} = "G4_Pb";
        $detector{"style"} = 1;
        print_det(\%main::configuration, \%detector);
    }
}

# Crystals: all daughters of the mucal mother, named mucal_<idX>_<idY>_<component>
sub build_crystals {
    my $mother = "mucal";

    # crystal names sorted by component number
    my @crystals =
        map  { $_->[0] }
        sort { $a->[1] <=> $b->[1] }
        map  { /^mucal_(\d+)_(\d+)_(\d+)$/ ? [$_, $3] : () }
        grep { ($mothers->{$_} // "") eq $mother }
        keys %$mothers;

    foreach my $vname (@crystals) {
        my ($idX, $idY, $component) = $vname =~ /^mucal_(\d+)_(\d+)_(\d+)$/;

        my %detector = init_det();
        $detector{"name"} = $vname;
        $detector{"mother"} = $mothers->{$vname};
        $detector{"pos"} = $positions->{$vname};
        $detector{"rotation"} = $rotations->{$vname};
        $detector{"type"} = $types->{$vname};
        $detector{"dimensions"} = $dimensions->{$vname};

        $detector{"description"} = "crystal $idX $idY";
        $detector{"color"} = "ff11aa";
        $detector{"material"} = "G4_PbWO4";
        $detector{"mfield"} = "no";
        $detector{"visible"} = 1;
        $detector{"style"} = 1;
        $detector{"sensitivity"} = "mucal";
        $detector{"hit_type"} = "mucal";
        $detector{"identifiers"} = "ih manual $idX iv manual $idY";
        print_det(\%main::configuration, \%detector);
    }
}

1;
