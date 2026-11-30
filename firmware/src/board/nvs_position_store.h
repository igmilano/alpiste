#pragma once

#include "ports.h"

class NvsPositionStore : public alpiste::PositionStore {
public:
    std::optional<int32_t> load() override;
    void save(int32_t position) override;
    void invalidate() override;
};
