#include "scd41_protocol.h"

namespace alpiste::scd41 {

uint8_t crc8(const uint8_t* data, size_t length) {
    constexpr uint8_t kPolynomial = 0x31;
    uint8_t crc = 0xFF;
    for (size_t i = 0; i < length; ++i) {
        crc ^= data[i];
        for (int bit = 0; bit < 8; ++bit) {
            crc = (crc & 0x80) ? static_cast<uint8_t>((crc << 1) ^ kPolynomial)
                               : static_cast<uint8_t>(crc << 1);
        }
    }
    return crc;
}

bool decodeWord(const uint8_t* frame, uint16_t& word) {
    if (crc8(frame, 2) != frame[2]) {
        return false;
    }
    word = static_cast<uint16_t>((frame[0] << 8) | frame[1]);
    return true;
}

bool isDataReady(uint16_t statusWord) {
    return (statusWord & 0x07FF) != 0;
}

DecodeResult decodeMeasurement(const uint8_t* frame, Measurement& measurement) {
    uint16_t rawCo2 = 0;
    uint16_t rawTemperature = 0;
    uint16_t rawHumidity = 0;
    if (!decodeWord(frame, rawCo2) || !decodeWord(frame + kWordFrameSize, rawTemperature) ||
        !decodeWord(frame + 2 * kWordFrameSize, rawHumidity)) {
        return DecodeResult::CrcMismatch;
    }
    if (rawCo2 == 0) {
        return DecodeResult::InvalidData;
    }
    measurement.co2Ppm = rawCo2;
    measurement.temperatureC = -45.0f + 175.0f * static_cast<float>(rawTemperature) / 65535.0f;
    measurement.humidityPercent = 100.0f * static_cast<float>(rawHumidity) / 65535.0f;
    return DecodeResult::Ok;
}

}  // namespace alpiste::scd41
