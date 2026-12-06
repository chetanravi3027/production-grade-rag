
from app.evaluation.retrieval_metrics import reciprocal_rank

# Relevant chunk at rank 3
print("Test 1:", reciprocal_rank([5, 4, 0], [0]))

# Relevant chunk at rank 2
print("Test 2:", reciprocal_rank([5, 0, 4], [0]))

# Relevant chunk at rank 1
print("Test 3:", reciprocal_rank([2, 3, 5], [2]))

# No relevant chunk found
print("Test 4:", reciprocal_rank([5, 4, 3], [0]))
