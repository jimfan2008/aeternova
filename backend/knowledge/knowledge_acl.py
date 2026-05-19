import logging
from typing import Any, Optional
from .exceptions import PermissionDenied

logger = logging.getLogger(__name__)

LEVEL_HIERARCHY = {"集团": 0, "公司": 1, "部门": 2, "个人": 3}


class KnowledgeACL:
    async def check_view_permission(self, user: dict, knowledge: dict) -> bool:
        level = knowledge.get("level", "集团")
        user_level = user.get("level", "个人")
        user_id = user.get("id", "")
        creator_id = knowledge.get("creator_id", "")

        if level == "集团":
            return True
        if level == "公司":
            if user_level == "个人":
                return False
            company_id = knowledge.get("company_id")
            user_company = user.get("company_id")
            if company_id and user_company and company_id != user_company:
                return False
            return True
        if level == "部门":
            if user_level in ("集团", "公司"):
                return False
            dept_id = knowledge.get("department_id")
            user_dept = user.get("department_id")
            if dept_id and user_dept and dept_id != user_dept:
                return False
            return True
        if level == "个人":
            return user_id == creator_id
        return False

    async def check_edit_permission(self, user: dict, knowledge: dict) -> bool:
        if not await self.check_view_permission(user, knowledge):
            return False
        level = knowledge.get("level", "集团")
        user_id = user.get("id", "")
        creator_id = knowledge.get("creator_id", "")
        if level == "个人":
            return user_id == creator_id
        if level in ("集团", "公司", "部门"):
            user_level = user.get("level", "个人")
            hierarchy = {"集团": 0, "公司": 1, "部门": 2, "个人": 3}
            return hierarchy.get(user_level, 99) <= hierarchy.get(level, 99)
        return False

    async def assert_view_permission(self, user: dict, knowledge: dict):
        if not await self.check_view_permission(user, knowledge):
            raise PermissionDenied(f"User {user.get('id')} does not have view permission")

    async def assert_edit_permission(self, user: dict, knowledge: dict):
        if not await self.check_edit_permission(user, knowledge):
            raise PermissionDenied(f"User {user.get('id')} does not have edit permission")
