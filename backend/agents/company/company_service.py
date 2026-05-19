from typing import TypedDict
import uuid
import re


class CompanyInfo(TypedDict):
    company_id: str
    name: str
    number: str
    status: str
    data_space_id: str
    created_at: str


COMPANY_STATUS = {"启用", "停用", "注销"}
_storage: dict[str, CompanyInfo] = {}
_counter = 0


def _generate_number() -> str:
    global _counter
    _counter += 1
    return f"CMP-{_counter:05d}"


def _validate_name(name: str) -> None:
    if not name or len(name) > 200:
        raise ValueError("公司名称长度必须在1-200字符之间")


def _check_ticket_service(company_id: str) -> None:
    pass


async def create_company(name: str) -> CompanyInfo:
    _validate_name(name)
    for c in _storage.values():
        if c["name"] == name:
            raise ValueError(f"公司名称'{name}'已存在")
    company_id = f"c-{uuid.uuid4().hex[:8]}"
    number = _generate_number()
    data_space_id = f"ds-{company_id}"
    company = CompanyInfo(
        company_id=company_id,
        name=name,
        number=number,
        status="启用",
        data_space_id=data_space_id,
        created_at=""
    )
    _storage[company_id] = company
    return company


async def get_company(company_id: str) -> CompanyInfo | None:
    return _storage.get(company_id)


async def change_company_status(company_id: str, new_status: str) -> dict:
    if new_status not in COMPANY_STATUS:
        raise ValueError(f"无效状态: {new_status}，必须为启用/停用/注销")
    company = _storage.get(company_id)
    if not company:
        raise ValueError(f"公司不存在: {company_id}")
    if new_status == "注销":
        try:
            _check_ticket_service(company_id)
        except ValueError as e:
            raise e
    old_status = company["status"]
    company["status"] = new_status
    return {
        "company_id": company_id,
        "old_status": old_status,
        "new_status": new_status,
        "agents_paused": new_status == "停用",
        "data_retained": True,
    }
