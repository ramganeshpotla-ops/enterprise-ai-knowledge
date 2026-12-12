from io import BytesIO

from fastapi import UploadFile

from app.storage import save_file


def test_save_file():
    file_content = b"This is a sample PDF content"

    uploaded_file = UploadFile(
        filename="sample.pdf",
        file=BytesIO(file_content)
    )

    saved_path = save_file(uploaded_file)

    with open(saved_path, "rb") as saved_file:
        assert saved_file.read() == file_content


def test_save_file_generates_unique_names():
    file1 = UploadFile(
        filename="report.pdf",
        file=BytesIO(b"First file")
    )

    file2 = UploadFile(
        filename="report.pdf",
        file=BytesIO(b"Second file")
    )

    path1 = save_file(file1)
    path2 = save_file(file2)

    assert path1 != path2