//! Select exactly one record per dense tab slot in first-seen order.
//! Input words hold a slot number followed by two bits (has history, active).
//! No page data, window handles or persistent identifiers enter this module.

fn select(words: &[u32], chosen: &mut [u32]) -> Option<usize> {
    let mut count = 0;
    for (index, word) in words.iter().copied().enumerate() {
        let slot = (word >> 2) as usize;
        if slot > count || slot >= chosen.len() {
            return None;
        }
        if slot == count {
            chosen[slot] = index as u32;
            count += 1;
        } else {
            let kept = words[chosen[slot] as usize] & 3;
            let rank = word & 3;
            // Real history always wins. On an active/active tie use the
            // latest snapshot. Unfocused ties retain the first snapshot.
            if rank > kept || (rank == kept && rank & 1 != 0) {
                chosen[slot] = index as u32;
            }
        }
    }
    Some(count)
}

/// Return the number of results, or zero for empty or malformed input.
///
/// # Safety
/// The caller supplies two disjoint, properly aligned buffers of `len` u32s.
/// The first is readable and the second is initialized and writable. Both
/// remain valid for this call. No pointers are retained.
#[no_mangle]
pub unsafe extern "C" fn shallette_select_tabs(
    records: *const u32,
    len: u32,
    chosen: *mut u32,
) -> u32 {
    if len == 0 || len > 1 << 20 || records.is_null() || chosen.is_null() {
        return 0;
    }
    let words = unsafe { core::slice::from_raw_parts(records, len as usize) };
    let output = unsafe { core::slice::from_raw_parts_mut(chosen, len as usize) };
    select(words, output).unwrap_or(0) as u32
}

#[cfg(test)]
mod tests {
    use super::select;
    #[test]
    fn order_and_replacement() {
        let mut dst = [99; 4];
        assert_eq!(select(&[1, 6, 2, 7, 1, 10, 10, 7, 12], &mut dst), Some(4));
        assert_eq!(dst, [2, 7, 5, 8]);
        assert_eq!(select(&[0, 0, 0], &mut dst), Some(1));
        assert_eq!(dst[0], 0);
    }

    #[test]
    fn rejects_holes_and_short_buffers() {
        assert_eq!(select(&[], &mut []), Some(0));
        assert_eq!(select(&[0, 8], &mut [0; 2]), None);
        assert_eq!(select(&[2, 6], &mut [0; 1]), None);
        assert_eq!(select(&[u32::MAX], &mut [0]), None);
    }
}
