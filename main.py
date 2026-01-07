"""This module contains the function's business logic.

Use the automation_context module to wrap your function in an Automate context helper.
"""

from pydantic import Field, SecretStr
from speckle_automate import (
    AutomateBase,
    AutomationContext,
    execute_automate_function,
)

from flatten import flatten_base
from helpers import IssueCreator


class FunctionInputs(AutomateBase):
    """These are function author-defined values.

    Automate will make sure to supply them matching the types specified here.
    Please use the pydantic model schema to define your inputs:
    https://docs.pydantic.dev/latest/usage/models/
    """

    whisper_message: SecretStr = Field(title="This is a secret message")
    forbidden_speckle_type: str = Field(
        title="Forbidden speckle type",
        description=(
            "If a object has the following speckle_type,"
            " it will be marked with an error."
        ),
    )


def automate_function(
    automate_context: AutomationContext,
    function_inputs: FunctionInputs,
) -> None:
    """This is an example Speckle Automate function.

    Args:
        automate_context: A context-helper object that carries relevant information
            about the runtime context of this function.
            It gives access to the Speckle project data that triggered this run.
            It also has convenient methods for attaching results to the Speckle model.
        function_inputs: An instance object matching the defined schema.
    """
    # Get the root object
    root = automate_context.receive_version()

    # Get data objects
    data_objects = [
        obj
        for obj in flatten_base(root)
        if obj.speckle_type and "DataObject" in obj.speckle_type
    ]

    # Check embodied carbon
    objects_passing, objects_failing = [], []
    for obj in data_objects:
        carbon_factor = (
            (getattr(obj, "properties", {}) or {})
            .get("Property Sets", {})
            .get("FloodWallSheetPileWall", {})
            .get("EmbodiedCarbonPerKg (CO2e/kg)", {})
            .get("value")
        )
        if float(carbon_factor) < 2.0:
            objects_passing.append(obj)
        else:
            objects_failing.append(obj)

    print(f"Objects passing: {len(objects_passing)}")
    print(f"Objects failing: {len(objects_failing)}")

    # Create single issue for all failing objects
    if objects_failing:
        issue_creator = IssueCreator(automate_context)

        # Build description with failing application IDs
        app_ids = [getattr(obj, "applicationId", "") or "" for obj in objects_failing]
        description = f"Failed application IDs: {', '.join(app_ids)}"

        issue = issue_creator.create_issue_for_objects(
            title="Embodied carbon check failed",
            objects=objects_failing,
            description=description,
        )
        print(f"Created issue: {issue['id']} - {issue['title']}")

    # Mark run success - function completed correctly
    if objects_failing:
        automate_context.mark_run_success(
            f"Created {len(objects_failing)} issues for objects exceeding carbon threshold"
        )
    else:
        automate_context.mark_run_success("All objects passed embodied carbon check")


# Make sure to call the function with the executor
if __name__ == "__main__":
    # NOTE: always pass in the automate function by its reference; do not invoke it!
    execute_automate_function(automate_function, FunctionInputs)
