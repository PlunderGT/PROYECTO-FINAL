"""
Schemas Pydantic — validación de datos entrada/salida
"""
from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime

# Lo que recibe el API al crear una conexión
class ConnectionCreate(BaseModel):
    nombre:        str
    motor:         str
    host:          str
    port:          int
    database_name: str
    user_name:     str
    password:      str  # contraseña en texto plano — se cifra antes de guardar

    @field_validator("motor")
    def motor_valido(cls, v):
        allowed = ["Oracle", "SQLServer", "PostgreSQL"]
        if v not in allowed:
            raise ValueError(f"Motor debe ser uno de: {allowed}")
        return v

    @field_validator("port")
    def port_valido(cls, v):
        if not (1 <= v <= 65535):
            raise ValueError("Puerto debe estar entre 1 y 65535")
        return v

# Lo que devuelve el API (sin contraseña)
class ConnectionResponse(BaseModel):
    id:            int
    nombre:        str
    motor:         str
    host:          str
    port:          int
    database_name: str
    user_name:     str
    status:        str
    created_at:    Optional[datetime]

    class Config:
        from_attributes = True