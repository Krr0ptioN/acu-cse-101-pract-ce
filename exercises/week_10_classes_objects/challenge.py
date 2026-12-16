
class Point:
    """Represents a point in 2D space."""

    def __init__(self, x=0.0, y=0.0):
        self.x = x
        self.y = y


class Rectangle:
    """Represents a rectangle with a bottom-left corner, width, and height."""

    def __init__(self, corner=None, width=0.0, height=0.0):
        self.corner = corner if corner is not None else Point(0.0, 0.0)
        self.width = width
        self.height = height


class Circle:
    """Represents a circle with a center Point and a radius."""

    def __init__(self, center=None, radius=0.0):
        self.center = center if center is not None else Point(0.0, 0.0)
        self.radius = radius


def distance_between_points(p1, p2):
    x_difference = p2.x - p1.x
    y_difference = p2.y - p1.y
    return (x_difference**2 + y_difference**2) ** 0.5


def rectangle_area(rect):
    return rect.width * rect.height


def point_in_circle(circle, point):
    return distance_between_points(circle.center, point) <= circle.radius


def move_rectangle_copy(rect, dx, dy):
    moved_corner = Point(
        rect.corner.x + dx,
        rect.corner.y + dy,
    )
    return Rectangle(moved_corner, rect.width, rect.height)
