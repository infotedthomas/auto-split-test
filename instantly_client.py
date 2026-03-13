"""Instantly API v2 client for campaign and lead management."""

import requests
import config


class InstantlyClient:
    def __init__(self):
        self.base = config.INSTANTLY_BASE_URL
        self.headers = {
            "Authorization": f"Bearer {config.INSTANTLY_API_KEY}",
            "Content-Type": "application/json",
        }

    def _get(self, path, params=None):
        r = requests.get(f"{self.base}{path}", headers=self.headers, params=params)
        r.raise_for_status()
        return r.json()

    def _post(self, path, json=None):
        r = requests.post(f"{self.base}{path}", headers=self.headers, json=json)
        r.raise_for_status()
        return r.json()

    def _patch(self, path, json=None):
        r = requests.patch(f"{self.base}{path}", headers=self.headers, json=json)
        r.raise_for_status()
        return r.json()

    def _delete(self, path, params=None):
        r = requests.delete(f"{self.base}{path}", headers=self.headers, params=params)
        r.raise_for_status()
        return r.json()

    # ---- Accounts ----

    def list_accounts(self):
        return self._get("/api/v2/accounts")

    # ---- Campaigns ----

    def list_campaigns(self):
        """List all campaigns. Returns paginated results."""
        items = []
        skip = 0
        limit = 100
        while True:
            data = self._get("/api/v2/campaigns", params={"limit": limit, "skip": skip})
            batch = data if isinstance(data, list) else data.get("items", data.get("data", []))
            if not batch:
                break
            items.extend(batch)
            if len(batch) < limit:
                break
            skip += limit
        return items

    def get_campaign(self, campaign_id):
        return self._get(f"/api/v2/campaigns/{campaign_id}")

    def create_campaign(self, name, subject, body, email_account):
        """Create a single-step, single-variant campaign."""
        payload = {
            "name": name,
            "email_list": [email_account],
            "campaign_schedule": config.SENDING_SCHEDULE,
            "daily_limit": config.DAILY_LIMIT,
            "stop_on_reply": True,
            "link_tracking": False,
            "open_tracking": True,
            "text_only": True,
            "sequences": [
                {
                    "steps": [
                        {
                            "type": "email",
                            "delay": 0,
                            "delay_unit": "days",
                            "variants": [
                                {
                                    "subject": subject,
                                    "body": body,
                                }
                            ],
                        }
                    ]
                }
            ],
        }
        return self._post("/api/v2/campaigns", json=payload)

    def activate_campaign(self, campaign_id):
        return self._post(f"/api/v2/campaigns/{campaign_id}/activate")

    def pause_campaign(self, campaign_id):
        return self._post(f"/api/v2/campaigns/{campaign_id}/pause")

    def get_campaign_analytics(self, campaign_id):
        """Get analytics for a specific campaign."""
        return self._get(f"/api/v2/campaigns/analytics", params={"campaign_id": campaign_id})

    # ---- Leads ----

    def add_leads_to_campaign(self, campaign_id, leads):
        """
        Add leads to a campaign. leads is a list of dicts with at least 'email'.
        Optional keys: 'first_name', 'last_name', 'company_name', 'personalization'.
        Sends in batches of 1000.
        """
        results = []
        for i in range(0, len(leads), 1000):
            batch = leads[i : i + 1000]
            payload = [
                {**lead, "campaign": campaign_id} for lead in batch
            ]
            r = self._post("/api/v2/leads/bulk/add", json=payload)
            results.append(r)
        return results

    def list_leads(self, campaign_id=None, limit=100):
        """List leads, optionally filtered by campaign."""
        payload = {"limit": limit}
        if campaign_id:
            payload["campaign_id"] = campaign_id
        return self._post("/api/v2/leads/list", json=payload)
