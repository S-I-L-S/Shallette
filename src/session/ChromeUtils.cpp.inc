// The result contains only indices into the JS-owned tab snapshots.
extern "C" uint32_t shallette_select_tabs(const uint32_t* aRecords,
                                           uint32_t aLength, uint32_t* aChosen);

/* static */
void ChromeUtils::SelectShalletteTabs(GlobalObject& aGlobal,
                                      const Sequence<uint32_t>& aRecords,
                                      nsTArray<uint32_t>& aChosen) {
  aChosen.Clear();
  const uint32_t length = aRecords.Length();
  if (!length || length > 1u << 20 ||
      !aChosen.SetLength(length, mozilla::fallible)) {
    return;
  }
  for (auto& value : aChosen) {
    value = 0;
  }
  const auto count = shallette_select_tabs(aRecords.Elements(), length,
                                           aChosen.Elements());
  aChosen.TruncateLength(count <= length ? count : 0);
}
