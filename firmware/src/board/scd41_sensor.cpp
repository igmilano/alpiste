#include "scd41_sensor.h"

namespace scd41 = alpiste::scd41;
using alpiste::Co2Reading;
using alpiste::SensorStatus;

namespace {

constexpr uint8_t kDataReadyPolls = 20;
constexpr uint32_t kDataReadyPollIntervalMs = 100;

}  // namespace

Scd41Sensor::Scd41Sensor(TwoWire& wire, alpiste::Clock& clock) : wire_(wire), clock_(clock) {}

void Scd41Sensor::begin(uint8_t sdaPin, uint8_t sclPin, bool afterPowerOn) {
    wire_.begin(sdaPin, sclPin);
    if (!afterPowerOn) {
        return;
    }
    // A sensor left in periodic mode by other firmware ignores single-shot commands.
    if (sendCommand(scd41::Command::StopPeriodicMeasurement)) {
        clock_.delayMillis(scd41::kStopPeriodicDurationMs);
    }
}

Co2Reading Scd41Sensor::measure() {
    if (!sendCommand(scd41::Command::MeasureSingleShot)) {
        return failure(SensorStatus::NotResponding);
    }
    clock_.delayMillis(scd41::kSingleShotDurationMs);

    bool ready = false;
    for (uint8_t poll = 0; poll < kDataReadyPolls && !ready; ++poll) {
        uint8_t statusFrame[scd41::kWordFrameSize];
        uint16_t status = 0;
        if (!sendCommand(scd41::Command::GetDataReadyStatus)) {
            return failure(SensorStatus::NotResponding);
        }
        clock_.delayMillis(scd41::kCommandDurationMs);
        if (!readFrame(statusFrame, sizeof(statusFrame))) {
            return failure(SensorStatus::NotResponding);
        }
        if (!scd41::decodeWord(statusFrame, status)) {
            return failure(SensorStatus::CrcMismatch);
        }
        ready = scd41::isDataReady(status);
        if (!ready) {
            clock_.delayMillis(kDataReadyPollIntervalMs);
        }
    }
    if (!ready) {
        return failure(SensorStatus::Timeout);
    }

    if (!sendCommand(scd41::Command::ReadMeasurement)) {
        return failure(SensorStatus::NotResponding);
    }
    clock_.delayMillis(scd41::kCommandDurationMs);
    uint8_t frame[scd41::kMeasurementFrameSize];
    if (!readFrame(frame, sizeof(frame))) {
        return failure(SensorStatus::NotResponding);
    }

    scd41::Measurement measurement{};
    switch (scd41::decodeMeasurement(frame, measurement)) {
        case scd41::DecodeResult::Ok:
            return Co2Reading{SensorStatus::Ok, measurement.co2Ppm, measurement.temperatureC,
                              measurement.humidityPercent};
        case scd41::DecodeResult::CrcMismatch:
            return failure(SensorStatus::CrcMismatch);
        case scd41::DecodeResult::InvalidData:
            break;
    }
    return failure(SensorStatus::InvalidData);
}

bool Scd41Sensor::sendCommand(scd41::Command command) {
    const auto code = static_cast<uint16_t>(command);
    wire_.beginTransmission(scd41::kI2cAddress);
    wire_.write(static_cast<uint8_t>(code >> 8));
    wire_.write(static_cast<uint8_t>(code & 0xFF));
    return wire_.endTransmission() == 0;
}

bool Scd41Sensor::readFrame(uint8_t* frame, size_t length) {
    const size_t received = wire_.requestFrom(scd41::kI2cAddress, length);
    if (received != length) {
        return false;
    }
    for (size_t i = 0; i < length; ++i) {
        frame[i] = static_cast<uint8_t>(wire_.read());
    }
    return true;
}

Co2Reading Scd41Sensor::failure(SensorStatus status) const {
    return Co2Reading{status, 0, 0.0f, 0.0f};
}
