"""适配器注册表：新的云服务在此登记，前端只认 try_on / edit 两个入口。"""
from tryon.adapters import aidge_aitryon, bailian_edit

TRY_ON_PROVIDERS = {"aidge_aitryon": aidge_aitryon.try_on}
EDIT_PROVIDERS = {"bailian_edit": bailian_edit.edit}
