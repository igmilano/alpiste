#pragma once

#include <array>
#include <cstdint>

#include "ports.h"

class Uln2003Coils : public alpiste::StepperCoils {
public:
    explicit Uln2003Coils(const std::array<uint8_t, 4>& inputPins);

    void begin();
    void energize(uint8_t coilMask) override;
    void release() override;

private:
    std::array<uint8_t, 4> pins_;
};
