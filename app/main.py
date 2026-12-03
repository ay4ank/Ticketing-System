from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import Base, engine, get_db

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Ticketing System", version="0.2.0")


@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/customers", response_model=schemas.CustomerRead, status_code=status.HTTP_201_CREATED)
def create_customer(customer_in: schemas.CustomerCreate, db: Session = Depends(get_db)):
    existing_customer = db.scalars(
        select(models.Customer).where(
            models.Customer.email == customer_in.email
        )
    ).first()

    if existing_customer:
        raise HTTPException(
            status_code=409,
            detail="A customer with this email already exists"
        )

    customer = models.Customer(**customer_in.model_dump())

    db.add(customer)
    db.commit()
    db.refresh(customer)

    return customer

@app.get("/customers", response_model=list[schemas.CustomerRead])
def list_customers(db: Session = Depends(get_db)):
    query = select(models.Customer)
    return db.scalars(query.order_by(models.Customer.id)).all()


@app.post(
    "/agents",
    response_model=schemas.AgentRead,
    status_code=status.HTTP_201_CREATED
)
def create_agent(agent_in: schemas.AgentCreate, db: Session = Depends(get_db)):
    existing_agent = db.scalars(
        select(models.Agent).where(
            models.Agent.email == agent_in.email
        )
    ).first()

    if existing_agent:
        raise HTTPException(
            status_code=409,
            detail="An agent with this email already exists"
        )

    agent = models.Agent(**agent_in.model_dump())

    db.add(agent)
    db.commit()
    db.refresh(agent)

    return agent


@app.get("/agents", response_model=list[schemas.AgentRead])
def list_agents(db: Session = Depends(get_db)):
    query = select(models.Agent)
    return db.scalars(query.order_by(models.Agent.id)).all()



@app.post("/tickets", response_model=schemas.TicketRead, status_code=status.HTTP_201_CREATED)
def create_ticket(ticket_in: schemas.TicketCreate, db: Session = Depends(get_db)):
    customer = db.get(models.Customer, ticket_in.customer_id)

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    ticket = models.Ticket(**ticket_in.model_dump())

    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    return ticket



@app.get("/tickets", response_model=list[schemas.TicketRead])
def list_tickets(
    status: models.TicketStatus | None = None,
    priority: models.TicketPriority | None = None,
    agent_id: int | None = None,
    unassigned: bool = False,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    query = select(models.Ticket)

    if search:
        search_term = f"%{search}%"
        query = query.where(
            models.Ticket.title.ilike(search_term) |
            models.Ticket.description.ilike(search_term)
        )

    if status:
        query = query.where(models.Ticket.status == status)

    if priority:
        query = query.where(models.Ticket.priority == priority)

    if agent_id is not None:
        query = query.where(models.Ticket.agent_id == agent_id)

    if unassigned:
        query = query.where(models.Ticket.agent_id.is_(None))

    return db.scalars(
        query.order_by(models.Ticket.created_at.desc())
    ).all()



@app.patch("/tickets/{ticket_id}", response_model=schemas.TicketRead)
def update_ticket(
    ticket_id: int, ticket_in: schemas.TicketUpdate, db: Session = Depends(get_db)
):
    ticket = db.get(models.Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    for field, value in ticket_in.model_dump(exclude_unset=True).items():
        setattr(ticket, field, value)
    db.commit()
    db.refresh(ticket)
    return ticket


@app.patch(
    "/tickets/{ticket_id}/assign/{agent_id}",
    response_model=schemas.TicketRead
)
def assign_ticket(
    ticket_id: int,
    agent_id: int,
    db: Session = Depends(get_db)
):
    ticket = db.get(models.Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    agent = db.get(models.Agent, agent_id)

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    ticket.agent_id = agent_id

    db.commit()
    db.refresh(ticket)

    return ticket



@app.delete("/tickets/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.get(models.Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    db.delete(ticket)
    db.commit()


@app.get("/")
def home():
    return {
        "message": "Welcome to the Ticketing System API",
        "docs": "/docs",
        "status": "running"
    }