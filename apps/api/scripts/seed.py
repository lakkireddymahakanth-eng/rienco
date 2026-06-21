from datetime import datetime, timezone
from uuid import uuid4

from models.customer import Customer
from models.installer import Installer
from models.quote import Quote
from models.customer_profile import CustomerProfile
from models.sequence_state import SequenceState


def build_seed_data():
    installer_id = uuid4()
    customer_id = uuid4()
    return {
        'installer': Installer(id=installer_id, name='Ava Installer', email='ava@example.com', phone='+3200000000'),
        'customer': Customer(
            id=customer_id,
            name='Mila Jensen',
            email='mila@example.com',
            phone='+3100000000',
            address='123 Solar Lane',
            city='Utrecht',
            country='NL',
            house_size_m2=140,
            roof_size_m2=85,
            roof_orientation='south',
            annual_energy_usage=4200,
            assigned_installer_id=installer_id,
            created_at=datetime.now(timezone.utc),
        ),
        'quote': Quote(
            id=uuid4(),
            customer_id=customer_id,
            system_size_kw=8.2,
            battery_included=True,
            quote_price=5000,
            cost_basis=3500,
            estimated_roi=13.5,
            payback_years=6.4,
            annual_savings=920,
            co2_offset=2100,
        ),
        'profile': CustomerProfile(
            id=uuid4(),
            customer_id=customer_id,
            family_score=72,
            investor_score=54,
            environmentalist_score=81,
            skeptic_score=33,
            confidence=74,
            ghost_risk=22,
            close_probability=68,
            current_state='QUOTE_SENT',
            updated_at=datetime.now(timezone.utc),
        ),
        'sequence_state': SequenceState(
            id=uuid4(),
            customer_id=customer_id,
            current_state='QUOTE_SENT',
            sequence_day=0,
            last_touch_at=datetime.now(timezone.utc),
            last_touch_channel='email',
            next_touch_due_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        ),
    }


if __name__ == '__main__':
    seed = build_seed_data()
    for name, row in seed.items():
        print(name, row)
