import time
from src.db_runner import get_schema_summary
from src.clarifier import check_ambiguity
from src.sql_generator import run_text_to_sql_with_retry

TEST_CASES = [
    # Ambiguous test cases with simulated user clarification & expected SQL intent check
    {
        "question": "Show me best customers",
        "is_ambiguous": True,
        "simulated_clarification": "Top 5 by total completed order amount all-time",
        "expected_sql_check": "SELECT",
    },
    {
        "question": "How is revenue doing?",
        "is_ambiguous": True,
        "simulated_clarification": "Total amount_paid for paid payments in the last 30 days",
        "expected_sql_check": "SELECT",
    },
    {
        "question": "Show recent orders",
        "is_ambiguous": True,
        "simulated_clarification": "Last 10 orders ordered by ordered_at descending",
        "expected_sql_check": "SELECT",
    },
    {
        "question": "Which payment method is performing best?",
        "is_ambiguous": True,
        "simulated_clarification": "Ranked by total amount_paid where payment_status is paid",
        "expected_sql_check": "SELECT",
    },
    {
        "question": "Show me high-value customers",
        "is_ambiguous": True,
        "simulated_clarification": "Customers with total completed order_amount greater than 100000",
        "expected_sql_check": "SELECT",
    },
    # Clear test cases
    {
        "question": "List top 5 cities by number of customers",
        "is_ambiguous": False,
        "simulated_clarification": None,
        "expected_sql_check": "SELECT",
    },
    {
        "question": "Show total amount_paid grouped by payment_method for paid payments",
        "is_ambiguous": False,
        "simulated_clarification": None,
        "expected_sql_check": "SELECT",
    },
    {
        "question": "Count total orders where order_status is completed",
        "is_ambiguous": False,
        "simulated_clarification": None,
        "expected_sql_check": "SELECT",
    },
    {
        "question": "Show top 10 customers by total order total_amount",
        "is_ambiguous": False,
        "simulated_clarification": None,
        "expected_sql_check": "SELECT",
    },
    {
        "question": "How many failed payments happened in total?",
        "is_ambiguous": False,
        "simulated_clarification": None,
        "expected_sql_check": "SELECT",
    },
]


def run_evaluation():
    schema = get_schema_summary()
    total = len(TEST_CASES)
    ambiguous_total = sum(1 for t in TEST_CASES if t["is_ambiguous"])

    baseline_exec_ok = 0
    clarified_exec_ok = 0
    ambiguity_detected_ok = 0
    clarified_aligned_ok = 0

    print(f"Running evaluation across {total} test cases ({ambiguous_total} ambiguous, {total - ambiguous_total} clear)...\n")

    for idx, case in enumerate(TEST_CASES, 1):
        q = case["question"]
        print(f"[{idx}/{total}] Question: {q}")

        # 1. Baseline run
        base_out = run_text_to_sql_with_retry(q, schema)
        if base_out["success"]:
            baseline_exec_ok += 1

        # 2. Clarified run
        decision = check_ambiguity(q, schema)
        detected = bool(decision.is_ambiguous)
        if detected == case["is_ambiguous"]:
            ambiguity_detected_ok += 1

        resolved_q = q
        if detected and case["simulated_clarification"]:
            resolved_q = f"{q} (Clarification: {case['simulated_clarification']})"

        clar_out = run_text_to_sql_with_retry(resolved_q, schema)
        if clar_out["success"]:
            clarified_exec_ok += 1
            if not case["is_ambiguous"] or detected:
                clarified_aligned_ok += 1

        print(
            f"  Baseline SQL OK: {base_out['success']} (attempts={base_out['attempts']}) | "
            f"Ambiguous Detected: {detected} (expected={case['is_ambiguous']}) | "
            f"Clarified SQL OK: {clar_out['success']} (attempts={clar_out['attempts']})"
        )
        time.sleep(1.5)  # Gentle pause to respect free-tier API rate limits

    base_rate = (baseline_exec_ok / total) * 100
    clar_rate = (clarified_exec_ok / total) * 100
    det_rate = (ambiguity_detected_ok / total) * 100
    align_rate = (clarified_aligned_ok / total) * 100

    print("\n=== Evaluation Summary ===")
    print(f"Total Test Cases           : {total}")
    print(f"Baseline SQL Execution Rate: {baseline_exec_ok}/{total} ({base_rate:.1f}%)")
    print(f"Clarified SQL Execution Rate: {clarified_exec_ok}/{total} ({clar_rate:.1f}%)")
    print(f"Ambiguity Detection Acc.   : {ambiguity_detected_ok}/{total} ({det_rate:.1f}%)")
    print(f"Clarified Intent Alignment : {clarified_aligned_ok}/{total} ({align_rate:.1f}%)")


if __name__ == "__main__":
    run_evaluation()