"""
Recommendation Engine for OneLead application.
Generates cross-sell and upsell recommendations based on customer data.
"""
import pandas as pd
from datetime import datetime, timedelta
from ..database.schema import get_connection
from ..database.queries import (
    get_install_base, get_service_credits, get_product_service_mapping,
    clear_recommendations, insert_recommendation
)


class RecommendationEngine:
    """Engine for generating cross-sell/upsell recommendations."""

    # Keywords for category classification
    HARDWARE_KEYWORDS = [
        'install & startup', 'hw upgrade', 'hardware', 'expansion',
        'rebalance', 'replacement', 'install and startup'
    ]

    SOFTWARE_KEYWORDS = [
        'os upgrade', 'firmware', 'software', 'license',
        'os deployment', 'db upgrade', 'patch'
    ]

    SERVICES_KEYWORDS = [
        'health check', 'migration', 'support', 'analysis',
        'configuration', 'assessment', 'remote copy', 'integration'
    ]

    def __init__(self):
        self.product_service_map = self._load_product_service_map()

    def _load_product_service_map(self):
        """Load and index product-service mappings."""
        df = get_product_service_mapping()
        mapping = {}
        for _, row in df.iterrows():
            product = row['product_name'].lower() if row['product_name'] else ''
            if product not in mapping:
                mapping[product] = []
            mapping[product].append({
                'category': row['product_category'],
                'service': row['service_name'],
                'sku': row['service_sku']
            })
        return mapping

    def _classify_category(self, rec_type, services_str):
        """Classify recommendation into hardware/services/software category."""
        services_lower = (services_str or '').lower()

        # EOL recommendations default to hardware (equipment replacement)
        if rec_type == 'eol':
            return 'hardware'

        # Expired support is always services (support contract renewal)
        if rec_type == 'expired_support':
            return 'services'

        # Credit expiry is services (consume credits on professional services)
        if rec_type == 'credit_expiry':
            return 'services'

        # For upsell, check the recommended services
        if any(kw in services_lower for kw in self.HARDWARE_KEYWORDS):
            return 'hardware'
        elif any(kw in services_lower for kw in self.SOFTWARE_KEYWORDS):
            return 'software'
        else:
            return 'services'

    def _match_product_to_services(self, product_name, product_platform):
        """Match a product to available services based on product name/platform."""
        if not product_name and not product_platform:
            return []

        services = []

        if product_platform:
            platform_lower = product_platform.lower()
            for product_key, svcs in self.product_service_map.items():
                if product_key in platform_lower or platform_lower in product_key:
                    services.extend(svcs)

        if product_name:
            name_lower = product_name.lower()
            product_keywords = {
                '3par': '3par', 'primera': 'primera', 'alletra': 'alletra',
                'nimble': 'nimble', 'msa': 'msa', 'storeonce': 'storeonce',
                'dl3': 'servers', 'dl5': 'servers', 'dl380': 'servers',
                'dl360': 'servers', 'proliant': 'servers', 'synergy': 'synergy',
                'c7000': 'c7000', 'simplivity': 'simplivity', 'nutanix': 'nutanix',
            }
            for keyword, product_type in product_keywords.items():
                if keyword in name_lower and product_type in self.product_service_map:
                    services.extend(self.product_service_map[product_type])

        seen = set()
        unique_services = []
        for svc in services:
            key = (svc['category'], svc['service'])
            if key not in seen:
                seen.add(key)
                unique_services.append(svc)

        return unique_services

    def generate_expired_support_recommendations(self):
        """Generate recommendations for products with expired/uncovered support."""
        install_base = get_install_base()
        count = 0

        expired = install_base[
            install_base['support_status'].str.contains('Expired|Uncovered', case=False, na=False)
        ]

        for st_id, group in expired.groupby('st_id'):
            for _, row in group.iterrows():
                services = self._match_product_to_services(
                    row['product_name'], row['product_platform']
                )

                if not services:
                    service_list = "Support Renewal, Health Check"
                else:
                    support_services = [s['service'] for s in services
                                       if any(k in s['service'].lower()
                                             for k in ['health check', 'support', 'firmware', 'upgrade'])]
                    service_list = ", ".join(support_services[:3]) if support_services else "Support Renewal"

                if 'Expired' in str(row['support_status']):
                    priority = 'high'
                    title = f"Renew support: {row['product_name']}"
                    description = f"Support expired. Status: {row['support_status']}"
                else:
                    priority = 'high'
                    title = f"Add coverage: {row['product_name']}"
                    description = f"Product uncovered. Status: {row['support_status']}"

                category = self._classify_category('expired_support', service_list)

                insert_recommendation(
                    st_id=st_id,
                    rec_type='expired_support',
                    category=category,
                    priority=priority,
                    title=title,
                    description=description,
                    product_serial=row['serial_number'],
                    product_name=row['product_name'],
                    services=service_list
                )
                count += 1

        print(f"Generated {count} expired support recommendations")
        return count

    def generate_eol_recommendations(self):
        """Generate recommendations for products at or approaching end-of-life."""
        install_base = get_install_base()
        count = 0
        today = datetime.now().date()
        six_months = today + timedelta(days=180)

        eol_products = install_base[install_base['end_of_life_date'].notna()].copy()
        eol_products['eol_date'] = pd.to_datetime(eol_products['end_of_life_date'], errors='coerce')

        for _, row in eol_products.iterrows():
            if pd.isna(row['eol_date']):
                continue

            eol_date = row['eol_date'].date()

            if eol_date <= six_months:
                services = self._match_product_to_services(
                    row['product_name'], row['product_platform']
                )

                migration_services = [s['service'] for s in services
                                     if any(k in s['service'].lower()
                                           for k in ['migration', 'upgrade', 'install'])]
                service_list = ", ".join(migration_services[:3]) if migration_services else "Migration Services, Hardware Refresh"

                if eol_date <= today:
                    priority = 'high'
                    title = f"Past EOL: {row['product_name']}"
                    description = f"EOL date: {eol_date}. Consider replacement."
                else:
                    days_until = (eol_date - today).days
                    priority = 'medium' if days_until > 90 else 'high'
                    title = f"Approaching EOL: {row['product_name']}"
                    description = f"EOL date: {eol_date} ({days_until} days)"

                category = self._classify_category('eol', service_list)

                insert_recommendation(
                    st_id=row['st_id'],
                    rec_type='eol',
                    category=category,
                    priority=priority,
                    title=title,
                    description=description,
                    product_serial=row['serial_number'],
                    product_name=row['product_name'],
                    services=service_list
                )
                count += 1

        print(f"Generated {count} EOL recommendations")
        return count

    def generate_credit_expiry_recommendations(self):
        """Generate recommendations for accounts with expiring service credits."""
        credits = get_service_credits()
        count = 0
        today = datetime.now().date()

        active_credits = credits[credits['active_credits'] > 0].copy()

        for st_id, group in active_credits.groupby('st_id'):
            total_credits = group['active_credits'].sum()

            expiring_soon = group[
                (group['expiry_category'].isin(['<90', '<180'])) |
                (pd.to_datetime(group['contract_end_date'], errors='coerce') <= pd.Timestamp(today + timedelta(days=180)))
            ]

            if not expiring_soon.empty:
                expiring_credits = expiring_soon['active_credits'].sum()
                has_urgent = expiring_soon['expiry_category'].isin(['<90']).any()

                if has_urgent:
                    priority = 'high'
                    title = f"{int(expiring_credits)} credits expiring soon"
                    description = "Credits expire within 90 days. Schedule service delivery."
                else:
                    priority = 'medium'
                    title = f"{int(expiring_credits)} credits expiring"
                    description = "Credits expire within 180 days. Plan service utilization."

                service_list = "Health Check, Firmware Upgrade, Performance Analysis"
                category = self._classify_category('credit_expiry', service_list)

                insert_recommendation(
                    st_id=st_id,
                    rec_type='credit_expiry',
                    category=category,
                    priority=priority,
                    title=title,
                    description=description,
                    product_serial=None,
                    product_name=None,
                    services=service_list
                )
                count += 1

        print(f"Generated {count} credit expiry recommendations")
        return count

    def generate_upsell_recommendations(self):
        """Generate upsell recommendations based on install base analysis."""
        install_base = get_install_base()
        count = 0

        for st_id, group in install_base.groupby('st_id'):
            products = group['product_name'].dropna().unique()
            platforms = group['product_platform'].dropna().unique()

            all_services = []
            for product in products:
                services = self._match_product_to_services(product, None)
                all_services.extend(services)

            for platform in platforms:
                services = self._match_product_to_services(None, platform)
                all_services.extend(services)

            upsell_services = [s for s in all_services
                             if any(k in s['service'].lower()
                                   for k in ['performance', 'analysis', 'optimization', 'assessment'])]

            if upsell_services:
                seen = set()
                unique_services = []
                for s in upsell_services:
                    if s['service'] not in seen:
                        seen.add(s['service'])
                        unique_services.append(s['service'])

                if unique_services:
                    service_list = ", ".join(unique_services[:3])
                    product_list = ", ".join(products[:3])
                    category = self._classify_category('upsell', service_list)

                    insert_recommendation(
                        st_id=st_id,
                        rec_type='upsell',
                        category=category,
                        priority='low',
                        title="Value-add services opportunity",
                        description=f"Additional services for: {product_list}",
                        product_serial=None,
                        product_name=product_list,
                        services=service_list
                    )
                    count += 1

        print(f"Generated {count} upsell recommendations")
        return count

    def generate_all_recommendations(self):
        """Generate all types of recommendations."""
        clear_recommendations()

        total = 0
        total += self.generate_expired_support_recommendations()
        total += self.generate_eol_recommendations()
        total += self.generate_credit_expiry_recommendations()
        total += self.generate_upsell_recommendations()

        print(f"Total recommendations generated: {total}")
        return total


if __name__ == "__main__":
    engine = RecommendationEngine()
    engine.generate_all_recommendations()
