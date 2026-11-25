#pragma once

#include <cstddef>
#include <cstdint>

namespace alpiste::scd41 {

constexpr uint8_t kI2cAddress = 0x62;

enum class Command : uint16_t {
    StopPeriodicMeasurement = 0x3F86,
    MeasureSingleShot = 0x219D,
    GetDataReadyStatus = 0xE4B8,
    ReadMeasurement = 0xEC05,
};

constexpr uint32_t kStopPeriodicDurationMs = 500;
constexpr uint32_t kSingleShotDurationMs = 5000;
constexpr uint32_t kCommandDurationMs = 1;

// Every 16-bit word on the wire is followed by its CRC byte.
constexpr size_t kWordFrameSize = 3;
constexpr size_t kMeasurementFrameSize = 3 * kWordFrameSize;

struct Measurement {
    uint16_t co2Ppm;
    float temperatureC;
    float humidityPercent;
};

enum class DecodeResult : uint8_t { Ok, CrcMismatch, InvalidData };

uint8_t crc8(const uint8_t* data, size_t length);

bool decodeWord(const uint8_t* frame, uint16_t& word);

bool isDataReady(uint16_t statusWord);

DecodeResult decodeMeasurement(const uint8_t* frame, Measurement& measurement);

}  // namespace alpiste::scd41
