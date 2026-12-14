from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from vercel.blob import BlobNotFoundError, sync


class PrivateBlobStorage(Storage):
    def _open(self, name, mode="rb"):
        if mode not in {"r", "rb"}:
            raise ValueError("Blob files can only be opened for reading.")

        try:
            result = sync.get_blob(name, access="private")
        except BlobNotFoundError as error:
            raise FileNotFoundError(name) from error
        return ContentFile(result.body, name=name)

    def _save(self, name, content):
        result = sync.put_blob(
            name,
            content.chunks(),
            access="private",
            content_length=content.size,
            content_type="application/octet-stream",
        )
        return result.pathname

    def size(self, name):
        try:
            return sync.head_blob(name).size
        except BlobNotFoundError as error:
            raise FileNotFoundError(name) from error

    def exists(self, name):
        try:
            self.size(name)
        except FileNotFoundError:
            return False
        return True

    def delete(self, name):
        sync.delete_blob(name)
