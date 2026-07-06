import pytest
from app.repositories.base import BaseRepository
from app.models.entities import Company
from app.schemas.entities import CompanyCreate, CompanyUpdate

class CompanyRepository(BaseRepository[Company, CompanyCreate, CompanyUpdate]):
    pass

@pytest.mark.asyncio
async def test_repository_crud(db_session):
    repo = CompanyRepository(Company)
    
    company_in = CompanyCreate(name="Repo Corp", reputation_tier=2)
    company = await repo.create(db_session, obj_in=company_in)
    assert company.name == "Repo Corp"
    assert company.id is not None
    
    fetched = await repo.get(db_session, company.id)
    assert fetched.id == company.id
    
    company_update = CompanyUpdate(name="Updated Corp")
    updated = await repo.update(db_session, db_obj=company, obj_in=company_update)
    assert updated.name == "Updated Corp"
    
    await repo.remove(db_session, id=company.id)
    deleted = await repo.get(db_session, company.id)
    assert deleted is None
