
from app.evaluation.retrieval_metrics import recall_at_k


retrieved_ids = [5, 4, 0]

relevant_ids = [0]

 
recall_1 = recall_at_k(
    retrieved_ids,
    relevant_ids,
    k=1      
)

recall_2 = recall_at_k(
    retrieved_ids,
    relevant_ids,
    k=2
)

recall_3 = recall_at_k(
    retrieved_ids,
    relevant_ids,
    k=3
)


print("Recall@1:", recall_1)
print("Recall@2:", recall_2)
print("Recall@3:", recall_3)
