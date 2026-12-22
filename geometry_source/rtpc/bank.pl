#!/usr/bin/perl -w

use strict;
use FindBin;
use lib "$FindBin::RealBin/../../api/perl";
use utils;
use bank;

use strict;
use warnings;

# Help Message
sub help()
{
	print "\n Usage: \n";
	print "   bank.pl <configuration filename>\n";
 	print "   Will create the CLAS12 BONUS bank\n";
 	print "   Note: The passport and .visa files must be present to connect to MYSQL. \n\n";
	exit;
}

# Make sure the argument list is correct
if( scalar @ARGV != 1)
{
	help();
	exit;
}

# Loading configuration file and parameters
our %configuration = load_configuration($ARGV[0]);

# One can change the "variation" here if one is desired different from the config.dat
# $configuration{"variation"} = "myvar";

# Variable Type is two chars.
# The first char:
#  R for raw integrated variables
#  D for dgt integrated variables
#  S for raw step by step variables
#  M for digitized multi-hit variables
#  V for voltage(time) variables
#
# The second char:
# i for integers
# d for doubles

my $bankId   = 1700;
my $bankname = "rtpc";

sub define_bank
{
	
	# uploading the hit definition
	insert_bank_variable(\%configuration, $bankname, "bankid", $bankId, "Di", "$bankname bank ID");
    insert_bank_variable(\%configuration, $bankname, "sector",      1, "Di", "Sector == 1");
    insert_bank_variable(\%configuration, $bankname, "layer",       2, "Di", "Pad Column");
    insert_bank_variable(\%configuration, $bankname, "component",   3, "Di", "Pad Row");
    insert_bank_variable(\%configuration, $bankname, "ADC_order",   4, "Di", "Order == 0");
    insert_bank_variable(\%configuration, $bankname, "ADC_time",    5, "Dd", "Time [ns]");
    insert_bank_variable(\%configuration, $bankname, "ADC_ADC",     6, "Di", "ADC");
    insert_bank_variable(\%configuration, $bankname, "ADC_ped",     7, "Di", "Pedestal");
	insert_bank_variable(\%configuration, $bankname, "hitn",         99, "Di", "hit number");
}

define_bank();

1;
