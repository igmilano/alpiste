#include "fault.h"

namespace alpiste {

Fault faultFor(SensorStatus status) {
    switch (status) {
        case SensorStatus::Ok:
            return Fault::None;
        case SensorStatus::NotResponding:
            return Fault::SensorNotResponding;
        case SensorStatus::CrcMismatch:
            return Fault::SensorCrcMismatch;
        case SensorStatus::Timeout:
            return Fault::SensorTimeout;
        case SensorStatus::InvalidData:
            return Fault::SensorInvalidData;
    }
    return Fault::SensorInvalidData;
}

uint8_t blinkCount(Fault fault) {
    switch (fault) {
        case Fault::None:
            return 0;
        case Fault::SensorNotResponding:
            return 2;
        case Fault::SensorCrcMismatch:
            return 3;
        case Fault::SensorTimeout:
            return 4;
        case Fault::SensorInvalidData:
            return 5;
    }
    return 0;
}

const char* faultName(Fault fault) {
    switch (fault) {
        case Fault::None:
            return "none";
        case Fault::SensorNotResponding:
            return "sensor not responding";
        case Fault::SensorCrcMismatch:
            return "sensor CRC mismatch";
        case Fault::SensorTimeout:
            return "sensor timeout";
        case Fault::SensorInvalidData:
            return "sensor invalid data";
    }
    return "unknown";
}

}  // namespace alpiste
