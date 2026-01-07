"""Geometry utilities for Speckle objects."""

from specklepy.objects.base import Base


def get_mesh_centroid(obj: Base) -> tuple[float, float, float]:
    display_value = getattr(obj, "displayValue", None)
    if not display_value:
        return (0.0, 0.0, 0.0)

    mesh = display_value[0]
    vertices = getattr(mesh, "vertices", None)
    if not vertices or len(vertices) < 3:
        return (0.0, 0.0, 0.0)

    # Vertices are stored flat: [x1, y1, z1, x2, y2, z2, ...]
    num_vertices = len(vertices) // 3
    sum_x = sum(vertices[i * 3] for i in range(num_vertices))
    sum_y = sum(vertices[i * 3 + 1] for i in range(num_vertices))
    sum_z = sum(vertices[i * 3 + 2] for i in range(num_vertices))

    return (sum_x / num_vertices, sum_y / num_vertices, sum_z / num_vertices)
