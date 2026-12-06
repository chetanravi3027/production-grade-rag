
import json
from langchain_qdrant import QdrantVectorStore
from app.embeddings import get_embedding_model
from app.evaluation.retrieval_metrics import recall_at_k, reciprocal_rank
from pathlib import Path
from datetime import datetime, timezone

# Step 1: Load evaluation questions
with open("data/evaluation/questions.json", "r", encoding="utf-8") as file:
    dataset = json.load(file)

# Step 2: Load embedding model
embedding_model = get_embedding_model()

# Step 3: Connect to existing Qdrant database
vector_store = QdrantVectorStore.from_existing_collection(
    embedding=embedding_model,
    path="data/qdrant_db",
    collection_name="rag_documents"
)

try:
    # Step 4: Create empty lists for evaluation scores
    recall_1_scores = []
    recall_3_scores = []
    mrr_scores = []

    # Step 5: Evaluate each question
    for item in dataset:
        question = item["question"]
        relevant_ids = item["relevant_ids"]

        # Retrieve top 3 documents
        documents = vector_store.similarity_search(
            question,
            k=3
        )

        # Extract chunk IDs
        retrieved_ids = [
            document.metadata.get("chunk_id")
            for document in documents
        ]

        # Calculate recall scores
        recall_1 = recall_at_k(
            retrieved_ids,
            relevant_ids,
            1
        )

        recall_3 = recall_at_k(
            retrieved_ids,
            relevant_ids,
            3
        )
        rr = reciprocal_rank(
          retrieved_ids,
          relevant_ids
        )

        # Store scores AFTER calculating them
        recall_1_scores.append(recall_1)
        recall_3_scores.append(recall_3)
        mrr_scores.append(rr)

        # Display individual question results
        print("\nQuestion:", question)
        print("Retrieved IDs:", retrieved_ids)
        print("Relevant IDs:", relevant_ids)
        print(f"Recall@1: {recall_1:.2f}")
        print(f"Recall@3: {recall_3:.2f}")

    # Step 6: Calculate average scores
   
    # Step 6: Calculate average scores
    if recall_1_scores:
        average_recall_1 = sum(recall_1_scores) / len(recall_1_scores)
        average_recall_3 = sum(recall_3_scores) / len(recall_3_scores)
        average_mrr = sum(mrr_scores) / len(mrr_scores)

        print("\n========== EVALUATION SUMMARY ==========")

        # Create a dictionary containing the evaluation results
        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_questions": len(dataset),
            "average_recall_at_1": average_recall_1,
            "average_recall_at_3": average_recall_3,
            "mean_reciprocal_rank": average_mrr
        }

        # Choose where to save the report
        report_path = Path("reports/evaluation_results.json")

        # Create the reports folder if it does not exist
        report_path.parent.mkdir(parents=True, exist_ok=True)

        # Write the dictionary into a JSON file
        with open(report_path, "w", encoding="utf-8") as file:
            json.dump(report, file, indent=4)

        print(f"\nReport saved to: {report_path}")
        print(f"Total Questions: {len(recall_1_scores)}")
        print(f"Average Recall@1: {average_recall_1:.2f}")
        print(f"Average Recall@3: {average_recall_3:.2f}")
        print(f"Mean Reciprocal Rank (MRR): {average_mrr:.2f}")

finally:
    # Step 7: Close Qdrant connection
    vector_store.client.close()
