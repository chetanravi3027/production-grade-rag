
def recall_at_k(retrieved_ids, relevant_ids, k):

    if k <= 0:
        raise ValueError("k must be greater than zero")

    if not relevant_ids:
        return 0.0

    top_k_ids = retrieved_ids[:k]

    relevant_set = set(relevant_ids)

    retrieved_set = set(top_k_ids)

    correctly_retrieved = relevant_set.intersection(
        retrieved_set
    )

    recall = len(correctly_retrieved) / len(relevant_set)

    return recall


def reciprocal_rank(retrieved_ids, relevant_ids):

    relevant_set = set(relevant_ids)

    for rank, chunk_id in enumerate(retrieved_ids, start=1):

        if chunk_id in relevant_set:
            return 1 / rank

    return 0.0


def mean_reciprocal_rank(all_retrieved_ids, all_relevant_ids):

    if len(all_retrieved_ids) != len(all_relevant_ids):
        raise ValueError("Both lists must have the same length")

    if not all_retrieved_ids:
        return 0.0

    scores = []

    for retrieved_ids, relevant_ids in zip(
        all_retrieved_ids,
        all_relevant_ids
    ):
        score = reciprocal_rank(retrieved_ids, relevant_ids)
        scores.append(score)

    return sum(scores) / len(scores)

def reciprocal_rank(retrieved_ids, relevant_ids):
    relevant_set = set(relevant_ids)

    for rank, chunk_id in enumerate(retrieved_ids, start=1):
        if chunk_id in relevant_set:
            return 1.0 / rank

    return 0.0
