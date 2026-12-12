"""Assign overlap group IDs to connected overlapping speaker turns."""


def add_overlap_groups(segments: list[dict]) -> list[dict]:
    """Return copied segments with transitive cross-speaker overlap groups.

    Two turns are connected when their time intervals overlap and they belong
    to different speakers. Connected turns share one group, including
    transitive overlaps (A overlaps B, B overlaps C).
    """
    result = [dict(segment, overlap_group=None) for segment in segments]
    if not result:
        return result

    order = sorted(
        range(len(result)),
        key=lambda index: (float(result[index]["start"]), float(result[index]["end"])),
    )
    parent = list(range(len(result)))
    has_overlap = set()

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    for position, left_index in enumerate(order):
        left = result[left_index]
        left_start, left_end = float(left["start"]), float(left["end"])
        for right_index in order[position + 1:]:
            right = result[right_index]
            right_start = float(right["start"])
            if right_start >= left_end:
                break
            right_end = float(right["end"])
            if (
                left.get("speaker_id") != right.get("speaker_id")
                and min(left_end, right_end) > max(left_start, right_start)
            ):
                union(left_index, right_index)
                has_overlap.add(left_index)
                has_overlap.add(right_index)

    roots = sorted({find(index) for index in has_overlap})
    group_ids = {root: f"overlap_{number}" for number, root in enumerate(roots, 1)}
    for index in has_overlap:
        result[index]["overlap_group"] = group_ids[find(index)]

    return result
