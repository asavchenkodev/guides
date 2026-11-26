from app import OrderIn
from pydantic import ValidationError
print(OrderIn.model_validate({"sku": "ABC-1234", "quantity": "7"}))
try:
    OrderIn.model_validate({"sku": "abc", "quantity": 0})
except ValidationError as e:
    for err in e.errors(): print(err["loc"], err["type"], "-", err["msg"])
