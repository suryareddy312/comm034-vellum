"""Managed identity adapters for document claims, private files and work signals."""
import json
import os
from azure.core import MatchConditions
from azure.core.exceptions import (ResourceNotFoundError, ResourceExistsError,
                                   ResourceModifiedError)
from azure.cosmos import CosmosClient, exceptions as cosmos
from azure.identity import ManagedIdentityCredential
from azure.storage.blob import BlobServiceClient
from azure.storage.queue import QueueClient, TextBase64EncodePolicy

MATCH = MatchConditions.IfNotModified


class AzureStore:
    def __init__(self):
        cred = ManagedIdentityCredential()
        self.client = CosmosClient(os.environ["CATALOGUE_URL"],credential=cred)
        db = self.client.get_database_client("vellum")
        self.docs = db.get_container_client("labels")
        self.blobs = BlobServiceClient(os.environ["BLOBS"],credential=cred)
        self.queue = QueueClient(os.environ["Work__queueServiceUri"], "labels",
                                 credential=cred, message_encode_policy=TextBase64EncodePolicy())
        self.book = self.blobs.get_blob_client("editions","collection.parquet")

    def get(self, key):
        try:
            return self.docs.read_item(item=key,partition_key=key)
        except cosmos.CosmosResourceNotFoundError:
            return None

    def create(self, doc):
        try:
            self.docs.create_item(doc)
            return True
        except cosmos.CosmosResourceExistsError:
            return False

    def dispatch(self, key, token, raw):
        self.blobs.get_blob_client("inbox",token).upload_blob(raw)
        self.queue.send_message(json.dumps([key,token]), time_to_live=600)

    def read(self, token):
        return self.blobs.get_blob_client("inbox",token).download_blob().readall()

    def discard(self, token):
        try:
            self.blobs.get_blob_client("inbox",token).delete_blob()
        except ResourceNotFoundError:
            pass

    def change(self, doc, state):
        patches = [dict(op="set",path="/state",value=state)]
        return self.docs.patch_item(item=doc["id"],partition_key=doc["id"],
                    patch_operations=patches,etag=doc["_etag"],match_condition=MATCH)

    def lock(self, doc):
        if doc["state"] != "waiting":
            return False
        try:
            doc.update(self.change(doc, "reading"))
            return True
        except cosmos.CosmosAccessConditionFailedError:
            return False

    def unlock(self, doc):
        self.change(doc, "waiting")

    def finish(self, doc):
        body = {k:v for k,v in doc.items() if not k.startswith("_")}
        self.docs.replace_item(item=doc["id"],body=body,etag=doc["_etag"],
                               match_condition=MATCH)

    def scan(self):
        return self.docs.query_items(
            query="SELECT c.id, c.result, c.finished FROM c WHERE c.state = 'ready'",
            enable_cross_partition_query=True)

    def snapshot(self):
        try:
            result = self.book.download_blob()
            return result.readall(),result.properties.etag
        except ResourceNotFoundError:
            return None,None

    def publish(self, payload, version):
        options = dict(overwrite=True,etag=version,match_condition=MATCH) if version else {}
        try:
            self.book.upload_blob(payload, **options)
            return True
        except (ResourceExistsError,ResourceModifiedError):
            return False
