def load_review_materials(run_path, case_path):
    """Step 1: Load the diagnosis and the evidence needed to review it."""
    raise NotImplementedError


def build_judge_prompt(materials, rubric_path):
    """Step 2: Prepare the judge's instructions and review materials."""
    raise NotImplementedError


def call_judge(prompt, judge_model):
    """Step 3: Ask the chosen model to review one diagnosis."""
    raise NotImplementedError


def validate_judgment(response):
    """Step 4: Check that the response contains usable scores and reasons."""
    raise NotImplementedError


def save_judgment(output_id, judgment, metadata, output_path):
    """Step 5: Save the assessment for later comparison with human scores."""
    raise NotImplementedError


def main():
    """Connect the steps once they are implemented."""

    print("Not implemented yet.")


if __name__ == "__main__":
    main()
