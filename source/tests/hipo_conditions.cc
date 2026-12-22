#include "hipo4/reader.h"
#include <iostream>

// Decode the report with the same dictionary reader used for the physics banks.
int main(int argc, char** argv) {
    if (argc != 4) return 1;
    hipo::reader reader;
    reader.open(argv[1]);
    hipo::dictionary dictionary;
    reader.readDictionary(dictionary);
    hipo::bank conditions(dictionary.getSchema("MC::Conditions"));
    hipo::bank config(dictionary.getSchema("RUN::config"));
    hipo::bank rf(dictionary.getSchema("RUN::rf"));
    hipo::event event;
    int count = 0;
    while (reader.next()) {
        reader.read(event);
        event.getStructure(config);
        event.getStructure(conditions);
        event.getStructure(rf);
        if (rf.getRows() != std::stoi(argv[3])) return 1;
        if (config.getRows() != 1 || (conditions.getRows() > 0) != (count == 0)) return 1;
        for (int i = 0; i < conditions.getRows(); ++i)
            std::cout.put(static_cast<char>(conditions.getByte("text", i)));
        ++count;
    }
    return count == std::stoi(argv[2]) ? 0 : 1;
}
