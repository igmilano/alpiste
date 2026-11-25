#include <unity.h>

#include "scd41_protocol.h"

namespace scd41 = alpiste::scd41;

namespace {

// 500 ppm, 25 C, 37 %RH.
const uint8_t kValidFrame[scd41::kMeasurementFrameSize] = {
    0x01, 0xF4, 0x33, 0x66, 0x67, 0xA2, 0x5E, 0xB9, 0x3C,
};

}  // namespace

void setUp() {}
void tearDown() {}

void test_crc_matches_the_datasheet_example() {
    const uint8_t data[] = {0xBE, 0xEF};
    TEST_ASSERT_EQUAL_HEX8(0x92, scd41::crc8(data, sizeof(data)));
}

void test_decode_word_checks_the_crc() {
    uint16_t word = 0;
    const uint8_t good[] = {0xBE, 0xEF, 0x92};
    const uint8_t bad[] = {0xBE, 0xEF, 0x93};
    TEST_ASSERT_TRUE(scd41::decodeWord(good, word));
    TEST_ASSERT_EQUAL_HEX16(0xBEEF, word);
    TEST_ASSERT_FALSE(scd41::decodeWord(bad, word));
}

void test_decodes_a_valid_measurement() {
    scd41::Measurement measurement{};
    TEST_ASSERT_EQUAL(scd41::DecodeResult::Ok, scd41::decodeMeasurement(kValidFrame, measurement));
    TEST_ASSERT_EQUAL_UINT16(500, measurement.co2Ppm);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 25.0f, measurement.temperatureC);
    TEST_ASSERT_FLOAT_WITHIN(0.01f, 37.0f, measurement.humidityPercent);
}

void test_rejects_a_corrupted_word_anywhere_in_the_frame() {
    for (size_t i = 0; i < scd41::kMeasurementFrameSize; ++i) {
        uint8_t frame[scd41::kMeasurementFrameSize];
        for (size_t j = 0; j < sizeof(frame); ++j) {
            frame[j] = kValidFrame[j];
        }
        frame[i] ^= 0x01;
        scd41::Measurement measurement{};
        TEST_ASSERT_EQUAL(scd41::DecodeResult::CrcMismatch, scd41::decodeMeasurement(frame, measurement));
    }
}

void test_zero_ppm_means_no_valid_measurement() {
    const uint8_t frame[scd41::kMeasurementFrameSize] = {
        0x00, 0x00, 0x81, 0x66, 0x67, 0xA2, 0x5E, 0xB9, 0x3C,
    };
    scd41::Measurement measurement{};
    TEST_ASSERT_EQUAL(scd41::DecodeResult::InvalidData, scd41::decodeMeasurement(frame, measurement));
}

void test_data_ready_uses_the_low_eleven_bits() {
    TEST_ASSERT_FALSE(scd41::isDataReady(0x0000));
    TEST_ASSERT_FALSE(scd41::isDataReady(0x8000));
    TEST_ASSERT_TRUE(scd41::isDataReady(0x0006));
    TEST_ASSERT_TRUE(scd41::isDataReady(0x8001));
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_crc_matches_the_datasheet_example);
    RUN_TEST(test_decode_word_checks_the_crc);
    RUN_TEST(test_decodes_a_valid_measurement);
    RUN_TEST(test_rejects_a_corrupted_word_anywhere_in_the_frame);
    RUN_TEST(test_zero_ppm_means_no_valid_measurement);
    RUN_TEST(test_data_ready_uses_the_low_eleven_bits);
    return UNITY_END();
}
