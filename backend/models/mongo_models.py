import uuid
from datetime import datetime, timedelta
from typing import Any, Optional


class TicketDetails:
    collection_name = "ticket_details"

    @staticmethod
    def get_schema() -> dict:
        return {
            "validator": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["ticket_id", "execution_trace", "attachments", "audit_log", "related_tickets"],
                    "properties": {
                        "ticket_id": {"bsonType": "string", "description": "关联工单ID"},
                        "execution_trace": {"bsonType": "array", "items": {"bsonType": "object"}},
                        "attachments": {
                            "bsonType": "array",
                            "items": {
                                "bsonType": "object",
                                "required": ["filename", "size", "url"],
                                "properties": {
                                    "filename": {"bsonType": "string"},
                                    "size": {"bsonType": "int"},
                                    "url": {"bsonType": "string"},
                                },
                            },
                        },
                        "audit_log": {
                            "bsonType": "array",
                            "items": {
                                "bsonType": "object",
                                "required": ["timestamp", "actor", "action"],
                                "properties": {
                                    "timestamp": {"bsonType": "date"},
                                    "actor": {"bsonType": "string"},
                                    "action": {"bsonType": "string"},
                                },
                            },
                        },
                        "related_tickets": {"bsonType": "array", "items": {"bsonType": "string"}},
                        "ttl_expiry": {"bsonType": "date"},
                    },
                }
            }
        }

    @staticmethod
    def get_indexes() -> list[dict]:
        return [
            {"keys": [("ticket_id", 1)], "unique": True},
            {"keys": [("ttl_expiry", 1)], "expireAfterSeconds": 0},
        ]

    @staticmethod
    def create_document(ticket_id: str) -> dict:
        return {
            "ticket_id": ticket_id,
            "execution_trace": [],
            "attachments": [],
            "audit_log": [],
            "related_tickets": [],
            "ttl_expiry": datetime.utcnow() + timedelta(days=365),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }


class ProcessDefinitions:
    collection_name = "process_definitions"

    @staticmethod
    def get_schema() -> dict:
        return {
            "validator": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["process_id", "nodes", "edges", "version", "status"],
                    "properties": {
                        "process_id": {"bsonType": "string"},
                        "nodes": {
                            "bsonType": "array",
                            "items": {
                                "bsonType": "object",
                                "required": ["id", "type", "config", "next_nodes"],
                                "properties": {
                                    "id": {"bsonType": "string"},
                                    "type": {"bsonType": "string"},
                                    "config": {"bsonType": "object"},
                                    "next_nodes": {"bsonType": "array", "items": {"bsonType": "string"}},
                                },
                            },
                        },
                        "edges": {
                            "bsonType": "array",
                            "items": {
                                "bsonType": "object",
                                "required": ["from", "to"],
                                "properties": {
                                    "from": {"bsonType": "string"},
                                    "to": {"bsonType": "string"},
                                    "condition": {"bsonType": "string"},
                                },
                            },
                        },
                        "version": {"bsonType": "string"},
                        "associated_goal_id": {"bsonType": "string"},
                        "status": {"bsonType": "string", "enum": ["draft", "published", "archived"]},
                    },
                }
            }
        }

    @staticmethod
    def get_indexes() -> list[dict]:
        return [
            {"keys": [("process_id", 1)], "unique": True},
        ]

    @staticmethod
    def create_document(process_id: str) -> dict:
        return {
            "process_id": process_id,
            "nodes": [],
            "edges": [],
            "version": "1.0",
            "associated_goal_id": "",
            "status": "draft",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }


class AgentMemories:
    collection_name = "agent_memories"

    @staticmethod
    def get_schema() -> dict:
        return {
            "validator": {
                "$jsonSchema": {
                    "bsonType": "object",
                    "required": ["agent_id", "memory_type", "content"],
                    "properties": {
                        "agent_id": {"bsonType": "string"},
                        "memory_type": {"bsonType": "string", "enum": ["short_term", "long_term", "episodic"]},
                        "content": {"bsonType": "object"},
                        "short_term": {"bsonType": "object"},
                        "long_term": {"bsonType": "object"},
                        "episodic": {"bsonType": "object"},
                        "ttl_expiry": {"bsonType": "date"},
                    },
                }
            }
        }

    @staticmethod
    def get_indexes() -> list[dict]:
        return [
            {"keys": [("agent_id", 1), ("memory_type", 1)]},
            {"keys": [("ttl_expiry", 1)], "expireAfterSeconds": 0},
        ]

    @staticmethod
    def create_document(agent_id: str, memory_type: str = "short_term") -> dict:
        doc = {
            "agent_id": agent_id,
            "memory_type": memory_type,
            "content": {},
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }
        if memory_type == "short_term":
            doc["ttl_expiry"] = datetime.utcnow() + timedelta(hours=24)
            doc["short_term"] = {"conversation_context": []}
        elif memory_type == "long_term":
            doc["long_term"] = {"historical_experience": []}
        elif memory_type == "episodic":
            doc["episodic"] = {"execution_trajectory": []}
        return doc
