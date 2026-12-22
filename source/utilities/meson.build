g4_prefix = run_command(pkgconf, '--variable=prefix', 'geant4', env : g4_pc_env, check : true).stdout().strip()
g4_info = configuration_data()
g4_info.set_quoted('GEMC_GEANT4_VERSION', g4_version)
g4_info.set_quoted('GEMC_GEANT4_PREFIX', g4_prefix)
configure_file(output : 'geant4_info.h', configuration : g4_info)

sub_dir_name = meson.current_source_dir().split('/').get(-1)
LD += {
    'name' : sub_dir_name,
    'sources' : files(
        'string_utilities.cc',
        'gemcOptions.cc',
        'lStdHep.cc',
        'lXDR.cc',
        'run_conditions.cc',
        'gemcUtils.cc'
    ),
    'headers' : files(
        'string_utilities.h',
        'gemcOptions.h',
        'lStdHep.cc',
        'lXDR.cc',
        'json.hpp',
        'run_conditions.cc',
        'gemcUtils.h'
    ),
    'dependencies' : [qt6_deps, clhep_deps, geant4_deps],
}
