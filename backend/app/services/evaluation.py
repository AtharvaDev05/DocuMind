from typing import List, Set, Any, Dict

def precision_at_k(retrieved_ids: List[Any], ground_truth_ids: Set[Any], k: int) -> float:
    """
    Computes Precision@K:
    Proportion of retrieved items in the top-K that are relevant.
    """
    if k <= 0 or not retrieved_ids:
        return 0.0
    top_k = retrieved_ids[:k]
    relevant_in_top_k = sum(1 for item_id in top_k if item_id in ground_truth_ids)
    return relevant_in_top_k / k

def recall_at_k(retrieved_ids: List[Any], ground_truth_ids: Set[Any], k: int) -> float:
    """
    Computes Recall@K:
    Proportion of all relevant items that were successfully retrieved in the top-K.
    """
    if not ground_truth_ids or k <= 0 or not retrieved_ids:
        return 0.0
    top_k = retrieved_ids[:k]
    relevant_in_top_k = sum(1 for item_id in top_k if item_id in ground_truth_ids)
    return relevant_in_top_k / len(ground_truth_ids)

def reciprocal_rank(retrieved_ids: List[Any], ground_truth_ids: Set[Any]) -> float:
    """
    Computes Reciprocal Rank (RR):
    1 / rank of the first relevant document in the retrieved list.
    """
    for rank, item_id in enumerate(retrieved_ids, start=1):
        if item_id in ground_truth_ids:
            return 1.0 / rank
    return 0.0

def mean_reciprocal_rank(eval_results: List[Dict[str, Any]]) -> float:
    """
    Computes Mean Reciprocal Rank (MRR) across multiple query evaluation items.
    """
    if not eval_results:
        return 0.0
    total_rr = sum(
        reciprocal_rank(item["retrieved_ids"], set(item["ground_truth_ids"]))
        for item in eval_results
    )
    return total_rr / len(eval_results)

def evaluate_retrieval_batch(eval_dataset: List[Dict[str, Any]], k: int = 5) -> Dict[str, float]:
    """
    Runs batch retrieval evaluation returning Mean Precision@K, Mean Recall@K, and MRR.
    """
    if not eval_dataset:
        return {"precision_at_k": 0.0, "recall_at_k": 0.0, "mrr": 0.0}

    precisions = []
    recalls = []
    rrs = []

    for item in eval_dataset:
        retrieved = item["retrieved_ids"]
        ground_truth = set(item["ground_truth_ids"])

        precisions.append(precision_at_k(retrieved, ground_truth, k))
        recalls.append(recall_at_k(retrieved, ground_truth, k))
        rrs.append(reciprocal_rank(retrieved, ground_truth))

    return {
        f"precision@{k}": sum(precisions) / len(precisions),
        f"recall@{k}": sum(recalls) / len(recalls),
        "mrr": sum(rrs) / len(rrs)
    }

