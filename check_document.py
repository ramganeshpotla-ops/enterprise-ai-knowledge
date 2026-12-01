from app.schemas.document import DocumentCreate
from pydantic import ValidationError

try:
    document = DocumentCreate(
        title = "Employee Handbook",
        filename = "handbook.pdf"
    )

    print("Valid document:")
    print(document.model_dump())


except ValidationError as e:
    print(e)
   
   
try:
    document = DocumentCreate(
        title = "Employee Handbook"
    )

except ValidationError as e:
    print("\n Invalid document:")
    print(e)