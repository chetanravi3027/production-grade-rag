import json
with open("data/evaluation/questions.json","r",encoding="utf-8") as file:
    dataset = json.load(file)

print("Total questions:",len(dataset))

for item in dataset:
    print("question:",item["question"])
    print("expected answer:",item["expected_answer"])
    print("Relevant Chunks IDs:",item["relevant_ids"])