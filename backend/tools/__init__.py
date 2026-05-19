from ._sys_install import call as _sys_install_call
from ._sys_init_config import call as _sys_init_config_call
from ._sys_bootstrap_agent import call as _sys_bootstrap_agent_call
from ._sys_knowledge_seed import call as _sys_knowledge_seed_call
from ._sys_health_check import call as _sys_health_check_call
from ._ticket import ticket_create as _ticket_create_fn, ticket_update as _ticket_update_fn
from ._notify_user import call as _notify_user_call
from ._data_isolation import call as _data_isolation_call


async def sys_install(components=None):
    return await _sys_install_call(components)


async def sys_init_config():
    return await _sys_init_config_call()


async def sys_bootstrap_agent(template=None, name=None, level=None, role=None, capabilities=None):
    return await _sys_bootstrap_agent_call(template, name, level, role, capabilities)


async def sys_knowledge_seed():
    return await _sys_knowledge_seed_call()


async def sys_health_check():
    return await _sys_health_check_call()


async def ticket_create(来源, 类型, 指令内容, 执行主体, 关联目标=None):
    return await _ticket_create_fn(来源, 类型, 指令内容, 执行主体, 关联目标)


async def ticket_update(编号, 状态=None, 成果=None):
    return await _ticket_update_fn(编号, 状态, 成果)


async def notify_user(content="", type="text", channel="web", level="info", data=None, url=None, actions=None, recipients=None):
    return await _notify_user_call(content, type, channel, level, data, url, actions, recipients)


async def data_isolation(actor, action, target_company, actor_company=None, resource="data", scope="internal"):
    return await _data_isolation_call(actor, action, target_company, actor_company, resource, scope)
