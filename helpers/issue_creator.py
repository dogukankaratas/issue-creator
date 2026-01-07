"""Issue creator for Speckle projects."""

from gql import gql
from speckle_automate import AutomationContext
from specklepy.objects.base import Base

from helpers.geometry import get_mesh_centroid


class IssueCreator:
    """Creates issues in Speckle projects with 3D viewer state."""

    # 1x1 transparent PNG as placeholder screenshot
    DEFAULT_SCREENSHOT = (
        "data:image/png;base64,"
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    )

    def __init__(self, automate_context: AutomationContext):
        """Initialize the issue creator."""
        self.context = automate_context
        self.client = automate_context.speckle_client
        run_data = automate_context.automation_run_data
        self.project_id = run_data.project_id
        self.model_id = run_data.triggers[0].payload.model_id
        self.version_id = run_data.triggers[0].payload.version_id
        self.resource_id_string = f"{self.model_id}@{self.version_id}"

    def create_issue_for_objects(
        self,
        title: str,
        objects: list[Base],
        description: str = "",
        camera_distance: float = 20.0,
    ) -> dict:
        """Create a single issue highlighting multiple objects.

        Args:
            title: The issue title.
            objects: List of Speckle objects to highlight.
            description: Issue description text.
            camera_distance: Distance from centroid for camera position.

        Returns:
            The created issue data as a dictionary.
        """
        if not objects:
            raise ValueError("At least one object is required")

        # Build selectedObjectApplicationIds for all objects
        selected_objects = {}
        for obj in objects:
            object_id = obj.id
            application_id = getattr(obj, "applicationId", "") or ""
            selected_objects[object_id] = application_id

        # Use first object's centroid for camera target
        first_obj = objects[0]
        centroid = get_mesh_centroid(first_obj)
        camera_position = [
            centroid[0] + camera_distance,
            centroid[1] + camera_distance,
            centroid[2] + camera_distance,
        ]

        viewer_state = self._build_viewer_state(
            selected_objects=selected_objects,
            target=list(centroid),
            camera_position=camera_position,
        )

        return self._execute_mutation(title, viewer_state, description)

    def _build_viewer_state(
        self,
        selected_objects: dict[str, str],
        target: list[float],
        camera_position: list[float],
    ) -> dict:
        """Build the viewer state for an issue."""
        return {
            "projectId": self.project_id,
            "sessionId": "",
            "viewer": {"metadata": {"filteringState": None}},
            "resources": {
                "request": {
                    "resourceIdString": self.resource_id_string,
                    "threadFilters": {
                        "includeArchived": False,
                        "loadedVersionsOnly": False,
                    },
                }
            },
            "ui": {
                "filters": {
                    "filterLogic": "all",
                    "hiddenObjectIds": [],
                    "propertyFilters": [],
                    "isolatedObjectIds": [],
                    "activeColorFilterId": None,
                    "selectedObjectApplicationIds": selected_objects,
                },
                "threads": {
                    "openThread": {
                        "isTyping": False,
                        "threadId": None,
                        "newThreadEditor": False,
                    }
                },
                "camera": {
                    "zoom": 1,
                    "target": target,
                    "position": camera_position,
                    "isOrthoProjection": False,
                },
                "sectionBox": None,
                "spotlightUserSessionId": None,
                "explodeFactor": 0,
            },
        }

    def _build_description_doc(self, text: str) -> dict:
        """Build the description document structure."""
        return {
            "type": "doc",
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": text}],
                }
            ],
        }

    def _execute_mutation(
        self, title: str, viewer_state: dict, description: str = ""
    ) -> dict:
        """Execute the GraphQL mutation to create an issue."""
        query = gql(
            """
            mutation CreateIssue($input: CreateIssueInput!) {
                projectMutations {
                    issues {
                        createIssue(input: $input) {
                            id
                            title
                            projectId
                        }
                    }
                }
            }
            """
        )

        params = {
            "input": {
                "projectId": self.project_id,
                "title": title,
                "resourceIdString": self.resource_id_string,
                "viewerState": viewer_state,
                "screenshot": self.DEFAULT_SCREENSHOT,
            }
        }

        if description:
            params["input"]["description"] = self._build_description_doc(description)

        result = self.client.httpclient.execute(query, params)
        return result["projectMutations"]["issues"]["createIssue"]
