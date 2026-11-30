#include "nvs_position_store.h"

#include <Preferences.h>

namespace {

constexpr const char* kNamespace = "alpiste";
constexpr const char* kPositionKey = "position";

}  // namespace

std::optional<int32_t> NvsPositionStore::load() {
    Preferences preferences;
    if (!preferences.begin(kNamespace, true)) {
        return std::nullopt;
    }
    std::optional<int32_t> position;
    if (preferences.isKey(kPositionKey)) {
        position = preferences.getInt(kPositionKey);
    }
    preferences.end();
    return position;
}

void NvsPositionStore::save(int32_t position) {
    Preferences preferences;
    if (preferences.begin(kNamespace, false)) {
        preferences.putInt(kPositionKey, position);
        preferences.end();
    }
}

void NvsPositionStore::invalidate() {
    Preferences preferences;
    if (preferences.begin(kNamespace, false)) {
        preferences.remove(kPositionKey);
        preferences.end();
    }
}
