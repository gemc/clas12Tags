#!/usr/bin/perl -w

use strict;
use warnings;
use FindBin;
use lib "$FindBin::RealBin/../../api/perl";
use utils;
use parameters;
use geometry;
use hit;
use bank;
use math;
use materials;
use Math::Trig;
use lib ("../");
use clas12_configuration_string;

# Help Message
sub help() {
    print "\n Usage: \n";
    print "   micromegas.pl <configuration filename>\n";
    print "   Will create the CLAS12 Micromegas BMT and FMT geometries, materials, bank and hit definitions\n";
    print "   Note: if the sqlite file does not exist, create one with:  ../../api/perl/sqlite.py -n ../../clas12.sqlite\n";
    exit;
}

# Make sure the argument list is correct
if (scalar @ARGV != 1) {
    help();
    exit;
}


# Loading configuration file and parameters
our %configuration = load_configuration($ARGV[0]);
our %parameters;

# import scripts
require "./materials.pl";
require "./bank.pl";
require "./hit.pl";
require "./bmt.pl";
require "./fmt.pl";


# subroutines create_system with arguments (variation, run number)
sub create_system {

    my $variation = shift;
    my $runNumber = shift;

    %parameters = get_parameters(%configuration);

    # materials, hits
    materials();
    define_hit();
    load_parameters_bmt();
    define_bmt();
    load_parameters_fmt();
    define_fmt();
}

# notice, for rgl_spring2025 there is no micromegas. In that case the FMT existence is set to 0. This is enough to guarantee the run number exists and no geometry is loaded.
my @variations = ("default", "rga_spring2018", "rga_fall2018", "rgf_spring2020", "rgm_fall2021_H", "rgc_summer2022", "rgd_fall2023", "rgk_fall2023", "rge_spring2024", "rgl_spring2025");
my @runs = clas12_runs(@variations);
$configuration{"supported_variations"} = \@variations;
my $system = $configuration{'detector_name'};

my @custom_variations = ("michel_9mmcopper");


# TEXT Factory
$configuration{"factory"} = "TEXT";
define_bank();
my $runNumber = 11;
foreach my $variation (@variations, @custom_variations) {
    $configuration{"variation"} = $variation;
    create_system($variation, $runNumber);
}

# SQLITE Factory
$configuration{"factory"} = "SQLITE";
define_bank();
foreach my $variation (@variations) {
    my $runNumber = clas12_run($variation);
    upload_parameters(\%configuration, "$system" . "__parameters_$variation.txt", "$system", "default", $runNumber);
}
upload_parameters(\%configuration, "micromegas__parameters_michel_9mmcopper.txt", "micromegas", "default", 30000);

foreach my $run (@runs) {
    print "   > Creating system for run $run \n";

    $configuration{"variation"} = "default";
    $configuration{"run_number"} = $run;
    create_system("default", $run);
}



