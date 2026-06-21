from __future__ import annotations

from typing import Any


def build_minimized_customer_payload(customer: dict[str, Any], quote: dict[str, Any], profile: dict[str, Any], installer_notes_summary: str) -> dict[str, Any]:
    return {
        'customer': {
            'name': customer.get('name'),
            'city': customer.get('city'),
            'country': customer.get('country'),
            'house_size_m2': customer.get('house_size_m2'),
            'roof_size_m2': customer.get('roof_size_m2'),
            'roof_orientation': customer.get('roof_orientation'),
            'annual_energy_usage': customer.get('annual_energy_usage')
        },
        'quote': {
            'system_size_kw': quote.get('system_size_kw'),
            'battery_included': quote.get('battery_included'),
            'quote_price': quote.get('quote_price'),
            'estimated_roi': quote.get('estimated_roi'),
            'payback_years': quote.get('payback_years'),
            'annual_savings': quote.get('annual_savings'),
            'co2_offset': quote.get('co2_offset')
        },
        'profile': profile,
        'installer_notes_summary': installer_notes_summary
    }
