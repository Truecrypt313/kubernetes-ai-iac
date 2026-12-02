"""Exercise the exact permission comparator embedded in the isolated API client."""

import ast
from collections import Counter
from copy import deepcopy
import json
import unittest

from restore_check import CLIENT


# Load only the actual client function, without executing login/network code.
definition = next(node for node in ast.parse(CLIENT).body
                  if isinstance(node, ast.FunctionDef) and node.name == "permissions_equal")
namespace = {"Counter": Counter, "json": json}
exec(compile(ast.Module(body=[definition], type_ignores=[]), "<client-comparator>", "exec"), namespace)
permissions_equal = namespace["permissions_equal"]


class PermissionComparisonTests(unittest.TestCase):
    def setUp(self):
        self.viewer = {
            "created": "2026-01-01T00:00:00Z", "updated": "2026-01-01T00:00:00Z",
            "dashboardId": 123, "uid": "test-dashboard", "userId": 0, "userUid": "",
            "teamId": 0, "teamUid": "", "role": "Viewer", "permission": 1,
            "permissionName": "View", "inherited": False, "isFolder": False,
            "slug": "test-dashboard", "title": "Test Dashboard", "url": "/d/test-dashboard",
            "userLogin": "", "userEmail": "", "userAvatarUrl": "", "team": "",
            "teamEmail": "", "teamAvatarUrl": "",
        }
        self.editor = {**self.viewer, "role": "Editor", "permission": 2, "permissionName": "Edit"}
        self.expected = [self.viewer, self.editor]

    def test_reordered_entries_and_object_keys_are_equal(self):
        actual = [dict(reversed(list(row.items()))) for row in reversed(self.expected)]
        self.assertTrue(permissions_equal(actual, self.expected))

    def test_changed_permissions_are_rejected(self):
        for field, value in [("permission", 4), ("permissionName", "Admin"), ("role", "Admin")]:
            with self.subTest(field=field):
                actual = deepcopy(self.expected)
                actual[0][field] = value
                self.assertFalse(permissions_equal(actual, self.expected))

    def test_missing_and_additional_entries_are_rejected(self):
        self.assertFalse(permissions_equal([self.viewer], self.expected))
        extra = {**self.viewer, "userId": 7, "userUid": "another-user"}
        self.assertFalse(permissions_equal([*self.expected, extra], self.expected))

    def test_every_metadata_and_identifier_field_is_compared(self):
        for field, value in self.viewer.items():
            if field in {"permission", "permissionName", "role"}:
                continue
            with self.subTest(field=field):
                actual = deepcopy(self.expected)
                actual[0][field] = not value if isinstance(value, bool) else value + 1 if isinstance(value, int) else value + "-changed"
                self.assertFalse(permissions_equal(actual, self.expected))

    def test_missing_field_is_distinct_from_null(self):
        actual = deepcopy(self.expected)
        actual[0]["newMetadata"] = None
        self.assertFalse(permissions_equal(actual, self.expected))

    def test_different_duplicate_counts_are_rejected(self):
        self.assertFalse(permissions_equal([self.viewer, self.viewer, self.editor], self.expected))
        self.assertFalse(permissions_equal([self.viewer, self.viewer, self.editor],
                                           [self.viewer, self.editor, self.editor]))

    def test_identical_duplicates_are_preserved(self):
        self.assertTrue(permissions_equal([self.viewer, self.editor, self.viewer],
                                          [self.editor, self.viewer, self.viewer]))

    def test_nested_field_values_remain_exact(self):
        expected = [{**self.viewer, "metadata": {"labels": ["first", "second"]}}]
        actual = [{**self.viewer, "metadata": {"labels": ["second", "first"]}}]
        self.assertFalse(permissions_equal(actual, expected))

    def test_empty_permissions_and_inputs_are_preserved(self):
        self.assertTrue(permissions_equal([], []))
        before = deepcopy(self.expected)
        self.assertTrue(permissions_equal(list(reversed(self.expected)), self.expected))
        self.assertEqual(self.expected, before)


if __name__ == "__main__":
    unittest.main()
