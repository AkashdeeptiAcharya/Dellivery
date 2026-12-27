
import json
from collections import Counter, defaultdict
from pathlib import Path

from conversation_service import classify_conversation

DATASET_PATH = Path(__file__).parent / "data" / "sample_conversations.jsonl"


def load_dataset():
    records = []

    with DATASET_PATH.open(encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def evaluate():
    records = load_dataset()

    total = len(records)
    correct = 0

    action_counts = Counter()
    predicted_counts = Counter()
    confusion = defaultdict(Counter)
    failures = []

    for record in records:
        expected = record["gold"]["action"]

        prediction = classify_conversation(
            reason_code=record["reason_code"],
            language=record["language"],
            customer_turns=record["customer_turns"],
        )

        predicted = prediction["action"]

        action_counts[expected] += 1
        predicted_counts[predicted] += 1
        confusion[expected][predicted] += 1

        if predicted == expected:
            correct += 1
        else:
            failures.append({
                "conversation_id": record["conversation_id"],
                "expected": expected,
                "predicted": predicted,
                "reason_code": record["reason_code"],
                "language": record["language"],
                "turn_count": len(record["customer_turns"]),
            })

    accuracy = correct / total * 100 if total else 0

    print("\n========== DELLIVERY EVALUATION ==========")
    print(f"Total conversations: {total}")
    print(f"Correct predictions: {correct}")
    print(f"Incorrect predictions: {total - correct}")
    print(f"Action accuracy: {accuracy:.2f}%")

    print("\n========== ACCURACY BY GOLD ACTION ==========")

    for action, count in sorted(action_counts.items()):
        action_correct = confusion[action][action]
        action_accuracy = action_correct / count * 100

        print(
            f"{action:<18} "
            f"{action_correct:>3}/{count:<3} "
            f"{action_accuracy:>7.2f}%"
        )

    print("\n========== PREDICTED ACTION DISTRIBUTION ==========")

    for action, count in predicted_counts.most_common():
        print(f"{action:<18} {count}")

    print("\n========== CONFUSION MATRIX ==========")
    print("Rows = expected, columns = predicted")

    all_actions = sorted(action_counts.keys())

    print(
        f"{'EXPECTED':<18}",
        *[f"{action:>14}" for action in all_actions],
    )

    for expected in all_actions:
        print(
            f"{expected:<18}",
            *[
                f"{confusion[expected][predicted]:>14}"
                for predicted in all_actions
            ],
        )

    print("\n========== FAILURE DETAILS ==========")

    failure_groups = Counter(
        (failure["expected"], failure["predicted"])
        for failure in failures
    )

    for (expected, predicted), count in failure_groups.most_common():
        print(
            f"Expected {expected}, predicted {predicted}: "
            f"{count} conversations"
        )

    print("\n========== RTO FAILURE IDS ==========")

    rto_failures = [
        failure
        for failure in failures
        if failure["expected"] == "rto"
        and failure["predicted"] == "close_politely"
    ]

    if rto_failures:
        for failure in rto_failures:
            print(
                f"ID: {failure['conversation_id']} | "
                f"Language: {failure['language']} | "
                f"Reason: {failure['reason_code']} | "
                f"Turns: {failure['turn_count']}"
            )
    else:
        print("No RTO-to-close_politely failures found.")

    print("\n==========================================")


if __name__ == "__main__":
    evaluate()
