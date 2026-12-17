#pragma once

#include "HitProcess.h"
#include <CCDB/Calibration.h>
#include <CCDB/CalibrationGenerator.h>
#include <CCDB/Model/Assignment.h>
#include <cmath>
#include <sstream>
#include <cstdlib>
#include <memory>
#include <stdexcept>

// A single CCDB connection and request suffix for a detector's run-dependent tables.
class RunCalibration {
public:
    RunCalibration(int run, const goptions& options, CalibrationReport& result)
        : suffix(":" + std::to_string(run) + ":" + options.optMap.at("DIGITIZATION_VARIATION").args),
          report(result)
    {
        runVariation = suffix;
        const auto& timestamp = options.optMap.at("DIGITIZATION_TIMESTAMP").args;
        if (timestamp != "no") suffix += ":" + timestamp;
        const char* connection = std::getenv("CCDB_CONNECTION");
        database.reset(ccdb::CalibrationGenerator::CreateCalibration(
            connection ? connection : "mysql://clas12reader@clasdb.jlab.org/clas12"));
        if (!database) throw std::runtime_error("Cannot connect to CCDB for run " + std::to_string(run));
        // The process owns each assignment until its numeric values have been copied.
        database->EnableCache(false);
    }

    using Table = std::vector<std::vector<double>>;

    std::unique_ptr<ccdb::Assignment> lookup(const std::string& path) const
    {
        std::unique_ptr<ccdb::Assignment> result(database->GetAssignment(path + suffix, false));
        report.assignments.emplace_back(path, result ? result->GetId() : -1);
        return result;
    }

    Table read(const std::string& path, size_t columns, size_t rows = 0) const
    {
        const auto request = path + suffix;
        auto assignment = lookup(path);
        if (!assignment) throw std::runtime_error("Missing " + request);
        const auto raw = assignment->GetData();
        if (raw.empty() || (rows && raw.size() != rows))
            throw std::runtime_error("Unexpected row count for " + request);

        Table data(raw.size(), std::vector<double>(columns));
        for (size_t i = 0; i < raw.size(); ++i) {
            if (raw[i].size() < columns) throw std::runtime_error("Incomplete row in " + request);
            for (size_t j = 0; j < columns; ++j) {
                std::istringstream field(raw[i][j]);
                double& value = data[i][j];
                if (!(field >> value) || !(field >> std::ws).eof() || !std::isfinite(value))
                    throw std::runtime_error("Invalid value in " + request + " row " + std::to_string(i + 1));
            }
        }
        return data;
    }

    std::string runVariation;
    std::string suffix;
private:
    CalibrationReport& report;
    std::unique_ptr<ccdb::Calibration> database;
};
