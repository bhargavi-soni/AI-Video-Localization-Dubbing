def add_overlap_groups(segments: list[dict]) -> list[dict]:
    result = [dict(s, overlap_group=None) for s in segments]
    group_number = 0
    for i, left in enumerate(result):
        overlapping = []
        for j in range(i + 1, len(result)):
            right = result[j]
            if right["start"] >= left["end"]:
                break
            if right["speaker_id"] != left["speaker_id"]:
                if min(left["end"], right["end"]) > max(left["start"], right["start"]):
                    overlapping.append(j)
        if overlapping:
            group_number += 1
            group = f"overlap_{group_number}"
            left["overlap_group"] = group
            for j in overlapping:
                result[j]["overlap_group"] = group
    return result