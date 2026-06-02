"""Yandex.Direct MCP tools — all tool definitions and async handlers."""

import asyncio
import json
import time
from typing import Any, Dict, List, Optional

import requests
import structlog
from mcp.types import Tool

from .api_client import YandexDirectAPI, PRODUCTION_URL, SANDBOX_URL

logger = structlog.get_logger(__name__)

# V4 API URLs (for Wordstat)
V4_PRODUCTION_URL = "https://api.direct.yandex.com/v4/json/"
V4_SANDBOX_URL = "https://api-sandbox.direct.yandex.com/v4/json/"

# Ad format constraints
MAX_TITLE1 = 56
MAX_TITLE2 = 30
MAX_TEXT = 81
MAX_SITELINK_TITLE = 30
MAX_SITELINKS_PER_SET = 8
MAX_CALLOUT = 25


class YandexDirectTools:
    """Complete MCP tool registry for Yandex.Direct API v5 + v4 (Wordstat)."""

    def __init__(self, token: str, use_sandbox: bool = False, client_login: Optional[str] = None,
                 accounts: Optional[Dict[str, Dict[str, str]]] = None):
        self.api = YandexDirectAPI(token=token, use_sandbox=use_sandbox, client_login=client_login)
        self.token = token
        self.client_login = client_login
        self.use_sandbox = use_sandbox
        self.v4_url = V4_SANDBOX_URL if use_sandbox else V4_PRODUCTION_URL
        # Multi-account registry: {name: {token, description, client_login?}}
        self._accounts = accounts or {}
        self._current_account: Optional[str] = None
        # Auto-detect which account is active at startup
        for name, acc in self._accounts.items():
            if acc["token"] == token:
                self._current_account = name
                break
        self._registry = self._register_all_tools()

    # ── helpers ──────────────────────────────────────────────────────

    async def _call(self, service: str, method: str, params: dict, timeout: int = 30) -> dict:
        """Async wrapper around the v5 API client."""
        return await asyncio.to_thread(self.api.call, service, method, params, timeout)

    def _call_v4_sync(self, method: str, param: Any) -> Any:
        """Synchronous call to Yandex.Direct API v4 (JSON)."""
        body: Dict[str, Any] = {"method": method, "locale": "ru", "token": self.token}
        if param is not None:
            body["param"] = param
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json; charset=utf-8",
            "Accept-Language": "ru",
        }
        if self.client_login:
            headers["Client-Login"] = self.client_login
        encoded_body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        resp = requests.post(self.v4_url, data=encoded_body, headers=headers, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        if "error_code" in data:
            raise Exception(f"Yandex v4 API error {data['error_code']}: {data.get('error_str', '')} — {data.get('error_detail', '')}")
        return data.get("data", data)

    async def _call_v4(self, method: str, param: Any = None) -> Any:
        return await asyncio.to_thread(self._call_v4_sync, method, param)

    # ── batch helpers ───────────────────────────────────────────────

    @staticmethod
    def _chunked(items: List[Any], size: int) -> List[List[Any]]:
        """Split a list into chunks of given max size (Yandex API v5 limits: campaigns 10/call, adgroups 1000, ads 100, keywords 1000)."""
        if size <= 0:
            return [items]
        return [items[i:i + size] for i in range(0, len(items), size)]

    @staticmethod
    def _parse_add_results(add_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Normalise Yandex AddResults array into per-item {id|errors|warnings} preserving order."""
        out: List[Dict[str, Any]] = []
        for r in add_results:
            entry: Dict[str, Any] = {}
            if "Id" in r:
                entry["id"] = r["Id"]
            if r.get("Errors"):
                entry["errors"] = r["Errors"]
            if r.get("Warnings"):
                entry["warnings"] = r["Warnings"]
            out.append(entry)
        return out

    # ── result-unwrapping helper ────────────────────────────────────

    @staticmethod
    def _unwrap_results(result: Dict[str, Any], key: str) -> Dict[str, Any]:
        """Парсит Yandex Direct ответ типа {<key>: [{Id: ...} | {Errors: [...]}]}.

        Yandex для batch-операций (delete/suspend/resume/moderate/archive)
        возвращает per-item массив, где каждый элемент либо имеет Id (успех),
        либо содержит Errors/Warnings. Без явной проверки клиент рискует
        принять молчаливый отказ за успех — поэтому всегда вытаскиваем явно.
        """
        items = result.get(key, []) or []
        ok_ids: List[int] = []
        errors: List[Dict[str, Any]] = []
        warnings: List[Dict[str, Any]] = []
        for r in items:
            if "Errors" in r and r["Errors"]:
                errors.extend(r["Errors"])
            elif "Id" in r:
                ok_ids.append(r["Id"])
            if "Warnings" in r and r["Warnings"]:
                warnings.extend(r["Warnings"])
        return {"ok_ids": ok_ids, "errors": errors, "warnings": warnings}

    # ── account switching ────────────────────────────────────────────

    def switch_account(self, account_name: str) -> Dict[str, Any]:
        """Switch to a different Yandex.Direct account by name."""
        if account_name not in self._accounts:
            available = list(self._accounts.keys())
            return {"success": False, "error": f"Unknown account '{account_name}'. Available: {available}"}
        acc = self._accounts[account_name]
        self.token = acc["token"]
        self.client_login = acc.get("client_login")
        self.api = YandexDirectAPI(
            token=self.token,
            use_sandbox=self.use_sandbox,
            client_login=self.client_login,
        )
        self.v4_url = V4_SANDBOX_URL if self.use_sandbox else V4_PRODUCTION_URL
        self._current_account = account_name
        return {"success": True, "account": account_name, "description": acc.get("description", "")}

    # ── MCP interface ────────────────────────────────────────────────

    def get_all_tools(self) -> List[Tool]:
        """Convert registry to MCP Tool objects."""
        tools = []
        for name, info in self._registry.items():
            props = {}
            required = []
            for pname, pdef in info.get("parameters", {}).items():
                prop: Dict[str, Any] = {"type": pdef["type"]}
                if "description" in pdef:
                    prop["description"] = pdef["description"]
                if "items" in pdef:
                    prop["items"] = pdef["items"]
                if "enum" in pdef:
                    prop["enum"] = pdef["enum"]
                if "default" in pdef:
                    prop["default"] = pdef["default"]
                props[pname] = prop
                if pdef.get("required"):
                    required.append(pname)
            # Add client_login to every tool for agency account support
            props["client_login"] = {
                "type": "string",
                "description": "Client login for agency account (e.g. cfa-balkon). Overrides default client_login from server config.",
            }
            schema: Dict[str, Any] = {"type": "object", "properties": props}
            if required:
                schema["required"] = required
            tools.append(Tool(name=name, description=info["description"], inputSchema=schema))
        return tools

    async def execute_tool(self, name: str, arguments: dict) -> dict:
        handler = self._registry.get(name, {}).get("handler")
        if not handler:
            return {"success": False, "error": f"Unknown tool: {name}"}

        # Override client_login per-call for agency accounts
        client_login = arguments.pop("client_login", None)
        old_api_login = self.api.client_login
        old_self_login = self.client_login
        if client_login:
            self.api.client_login = client_login
            self.client_login = client_login

        try:
            return await handler(arguments)
        except Exception as e:
            logger.error(f"Tool {name} failed: {e}")
            return {"success": False, "error": str(e), "tool": name}
        finally:
            self.api.client_login = old_api_login
            self.client_login = old_self_login

    # ── registry ─────────────────────────────────────────────────────

    def _register_all_tools(self) -> Dict[str, Dict[str, Any]]:
        tools: Dict[str, Dict[str, Any]] = {}
        tools.update(self._reg_multi_account())
        tools.update(self._reg_account())
        tools.update(self._reg_campaigns())
        tools.update(self._reg_ad_groups())
        tools.update(self._reg_ads())
        tools.update(self._reg_keywords())
        tools.update(self._reg_bids())
        tools.update(self._reg_extensions())
        tools.update(self._reg_dictionaries())
        tools.update(self._reg_wordstat())
        tools.update(self._reg_negative_keywords())
        tools.update(self._reg_changes())
        tools.update(self._reg_reports())
        return tools

    # ═══════════════════════════════════════════════════════════════
    # MULTI-ACCOUNT SWITCHING
    # ═══════════════════════════════════════════════════════════════

    def _reg_multi_account(self):
        return {
            "yd_list_accounts": {
                "description": "List all configured Yandex.Direct accounts and show which one is currently active",
                "handler": self._list_accounts,
                "parameters": {},
            },
            "yd_switch_account": {
                "description": "Switch to a different Yandex.Direct account by name (e.g. 'main', 'client2')",
                "handler": self._switch_account,
                "parameters": {
                    "account": {
                        "type": "string",
                        "description": "Account name to switch to",
                        "required": True,
                    },
                },
            },
        }

    async def _list_accounts(self, args: dict) -> dict:
        accounts = []
        for name, acc in self._accounts.items():
            accounts.append({
                "name": name,
                "description": acc.get("description", ""),
                "active": name == self._current_account,
            })
        return {
            "success": True,
            "current_account": self._current_account,
            "accounts": accounts,
        }

    async def _switch_account(self, args: dict) -> dict:
        account = args.get("account", "")
        if not account:
            return {"success": False, "error": "account parameter is required"}
        return self.switch_account(account)

    # ═══════════════════════════════════════════════════════════════
    # ACCOUNT
    # ═══════════════════════════════════════════════════════════════

    def _reg_account(self):
        return {
            "yd_get_account_info": {
                "description": "Get Yandex.Direct client account information (login, currency, permissions)",
                "handler": self._get_account_info,
                "parameters": {},
            },
        }

    async def _get_account_info(self, args: dict) -> dict:
        result = await self._call("clients", "get", {
            "FieldNames": [
                "Login", "ClientId", "CountryId", "Currency",
                "Grants", "Representatives", "Settings",
            ],
        })
        clients = result.get("Clients", [])
        return {"success": True, "account": clients[0] if clients else {}}

    # ═══════════════════════════════════════════════════════════════
    # CAMPAIGNS
    # ═══════════════════════════════════════════════════════════════

    def _reg_campaigns(self):
        return {
            "yd_get_campaigns": {
                "description": "List Yandex.Direct campaigns with optional filters by IDs, types, states, statuses",
                "handler": self._get_campaigns,
                "parameters": {
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "description": "Filter by campaign IDs"},
                    "types": {"type": "array", "items": {"type": "string"}, "description": "Filter by type: TEXT_CAMPAIGN, DYNAMIC_TEXT_CAMPAIGN, etc."},
                    "states": {"type": "array", "items": {"type": "string"}, "description": "Filter: ON, OFF, SUSPENDED, ENDED, ARCHIVED, etc."},
                    "statuses": {"type": "array", "items": {"type": "string"}, "description": "Filter: ACCEPTED, MODERATION, REJECTED, etc."},
                    "limit": {"type": "integer", "description": "Max campaigns to return (default 100)", "default": 100},
                },
            },
            "yd_create_campaign": {
                "description": "Create a Yandex.Direct text campaign. Supports Search-only, Network-only (РСЯ), or both.",
                "handler": self._create_campaign,
                "parameters": {
                    "name": {"type": "string", "required": True, "description": "Campaign name"},
                    "daily_budget": {"type": "number", "required": True, "description": "Daily budget in campaign currency units (e.g. 1000 rubles). Converted to micros automatically."},
                    "campaign_type": {"type": "string", "default": "search", "enum": ["search", "network"], "description": "Campaign type: 'search' (Search only, Network OFF), 'network' (РСЯ only, Search OFF)"},
                    "strategy": {"type": "string", "default": "HIGHEST_POSITION", "description": "Bidding strategy for the active placement: HIGHEST_POSITION, NETWORK_DEFAULT, WB_MAXIMUM_CLICKS, WB_MAXIMUM_CONVERSION_RATE, AVERAGE_CPC, AVERAGE_CPA, etc."},
                    "negative_keywords": {"type": "array", "items": {"type": "string"}, "description": "Campaign-level negative keywords"},
                    "region_ids": {"type": "array", "items": {"type": "integer"}, "description": "Geo targeting region IDs (e.g. [225] for Russia, [10174] for UAE). Default: all regions."},
                    "start_date": {"type": "string", "description": "Start date YYYY-MM-DD (default: today)"},
                    "bid_ceiling": {"type": "number", "description": "Max CPC bid in currency units (for network strategies). Optional."},
                    "average_cpc": {"type": "number", "description": "Target average CPC in currency units (for AVERAGE_CPC strategy). Default: 30."},
                    "metrika_counter_ids": {"type": "array", "items": {"type": "integer"}, "description": "Yandex.Metrika counter IDs to attach (max 5). Enables conversion tracking and yclid auto-tagging."},
                    "priority_goals": {"type": "array", "items": {"type": "object"}, "description": "Priority goals as [{goal_id: int, value: number}] where value is goal worth in currency units (0.01-37000000 AED). Required when using AVERAGE_CPA/optimization-by-conversions strategies."},
                },
            },
            "yd_create_campaigns": {
                "description": "Batch-create up to ~10 Yandex.Direct campaigns per API call (chunked automatically). Each item has the same fields as yd_create_campaign. Returns per-item results in input order.",
                "handler": self._create_campaigns_bulk,
                "parameters": {
                    "campaigns": {
                        "type": "array",
                        "required": True,
                        "items": {"type": "object"},
                        "description": "Array of campaign objects. Each: {name, daily_budget, campaign_type?, strategy?, negative_keywords?, region_ids?, start_date?, bid_ceiling?, average_cpc?, metrika_counter_ids?, priority_goals?}",
                    },
                },
            },
            "yd_update_campaigns": {
                "description": "Update Yandex.Direct campaign settings (name, budget, negative keywords, bidding strategy, campaign type)",
                "handler": self._update_campaigns,
                "parameters": {
                    "campaign_id": {"type": "integer", "required": True, "description": "Campaign ID to update"},
                    "name": {"type": "string", "description": "New campaign name"},
                    "daily_budget": {"type": "number", "description": "New daily budget in currency units"},
                    "negative_keywords": {"type": "array", "items": {"type": "string"}, "description": "New negative keywords list (replaces existing)"},
                    "campaign_type": {"type": "string", "enum": ["search", "network"], "description": "Switch campaign type: 'search' or 'network' (РСЯ)"},
                    "strategy": {"type": "string", "description": "Bidding strategy: HIGHEST_POSITION, NETWORK_DEFAULT, WB_MAXIMUM_CLICKS, WB_MAXIMUM_CONVERSION_RATE, AVERAGE_CPC, AVERAGE_CPA, etc."},
                    "excluded_sites": {"type": "array", "items": {"type": "string"}, "description": "Excluded placements (replaces existing). Domain names, mobile app IDs (e.g. com.fugo.wow), or SSP names (e.g. dsp-opera-exchange.yandex.ru). Max 1000 items."},
                    "settings": {"type": "object", "description": "TextCampaign settings as {Option: Value} pairs. E.g. {\"CAMPAIGN_EXACT_PHRASE_MATCHING_ENABLED\": \"YES\"}"},
                    "metrika_counter_ids": {"type": "array", "items": {"type": "integer"}, "description": "Yandex.Metrika counter IDs (replaces existing list, max 5). Pass [] to detach all counters."},
                    "priority_goals": {"type": "array", "items": {"type": "object"}, "description": "Priority goals as [{goal_id: int, value: number}] where value is in currency units (0.01-37000000). Replaces existing goals (Operation=SET)."},
                },
            },
            "yd_delete_campaigns": {
                "description": "Delete Yandex.Direct campaigns by IDs",
                "handler": self._campaign_action,
                "parameters": {
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "required": True, "description": "Campaign IDs to delete"},
                    "_action": {"type": "string", "default": "delete"},
                },
            },
            "yd_suspend_campaigns": {
                "description": "Suspend (pause) Yandex.Direct campaigns",
                "handler": self._campaign_action,
                "parameters": {
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "required": True, "description": "Campaign IDs to suspend"},
                    "_action": {"type": "string", "default": "suspend"},
                },
            },
            "yd_resume_campaigns": {
                "description": "Resume suspended Yandex.Direct campaigns",
                "handler": self._campaign_action,
                "parameters": {
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "required": True, "description": "Campaign IDs to resume"},
                    "_action": {"type": "string", "default": "resume"},
                },
            },
            "yd_archive_campaigns": {
                "description": "Archive Yandex.Direct campaigns",
                "handler": self._campaign_action,
                "parameters": {
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "required": True, "description": "Campaign IDs to archive"},
                    "_action": {"type": "string", "default": "archive"},
                },
            },
            "yd_unarchive_campaigns": {
                "description": "Unarchive Yandex.Direct campaigns",
                "handler": self._campaign_action,
                "parameters": {
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "required": True, "description": "Campaign IDs to unarchive"},
                    "_action": {"type": "string", "default": "unarchive"},
                },
            },
        }

    async def _get_campaigns(self, args: dict) -> dict:
        criteria: Dict[str, Any] = {}
        if args.get("campaign_ids"):
            criteria["Ids"] = args["campaign_ids"]
        if args.get("types"):
            criteria["Types"] = args["types"]
        if args.get("states"):
            criteria["States"] = args["states"]
        if args.get("statuses"):
            criteria["Statuses"] = args["statuses"]

        params: Dict[str, Any] = {
            "SelectionCriteria": criteria,
            "FieldNames": [
                "Id", "Name", "Type", "Status", "State",
                "DailyBudget", "StartDate", "EndDate",
                "Statistics", "NegativeKeywords", "ExcludedSites",
            ],
            "TextCampaignFieldNames": [
                "BiddingStrategy", "Settings", "CounterIds", "PriorityGoals",
            ],
        }
        limit = args.get("limit", 100)
        if limit:
            params["Page"] = {"Limit": limit}

        result = await self._call("campaigns", "get", params)
        campaigns = result.get("Campaigns", [])
        return {"success": True, "count": len(campaigns), "campaigns": campaigns}

    @staticmethod
    def _build_campaign_dict(args: dict) -> Dict[str, Any]:
        """Build a Yandex Campaign object from MCP args (shared between single + bulk creators)."""
        from datetime import date as date_cls
        budget_micros = int(args["daily_budget"] * 1_000_000)
        start = args.get("start_date", date_cls.today().isoformat())
        strategy = args.get("strategy", "HIGHEST_POSITION")
        campaign_type = args.get("campaign_type", "search")

        if campaign_type == "network":
            search_strategy = {"BiddingStrategyType": "SERVING_OFF"}
            weekly_budget = budget_micros * 7
            bid_ceiling = args.get("bid_ceiling")
            if strategy in ("WB_MAXIMUM_CLICKS", "HIGHEST_POSITION"):
                wb_params: Dict[str, Any] = {"WeeklySpendLimit": weekly_budget}
                if bid_ceiling:
                    wb_params["BidCeiling"] = int(bid_ceiling * 1_000_000)
                network_strategy = {"BiddingStrategyType": "WB_MAXIMUM_CLICKS", "WbMaximumClicks": wb_params}
            elif strategy == "WB_MAXIMUM_CONVERSION_RATE":
                wb_params = {"WeeklySpendLimit": weekly_budget}
                if bid_ceiling:
                    wb_params["BidCeiling"] = int(bid_ceiling * 1_000_000)
                network_strategy = {"BiddingStrategyType": "WB_MAXIMUM_CONVERSION_RATE", "WbMaximumConversionRate": wb_params}
            elif strategy == "AVERAGE_CPC":
                avg_cpc = int(args.get("average_cpc", 30) * 1_000_000)
                network_strategy = {
                    "BiddingStrategyType": "AVERAGE_CPC",
                    "AverageCpc": {"AverageCpc": avg_cpc, "WeeklySpendLimit": weekly_budget},
                }
            else:
                network_strategy = {"BiddingStrategyType": strategy}
        else:
            search_strategy = {"BiddingStrategyType": strategy}
            network_strategy = {"BiddingStrategyType": "SERVING_OFF"}

        campaign: Dict[str, Any] = {
            "Name": args["name"],
            "StartDate": start,
            "TextCampaign": {
                "BiddingStrategy": {"Search": search_strategy, "Network": network_strategy},
            },
        }
        if campaign_type != "network":
            campaign["DailyBudget"] = {"Amount": budget_micros, "Mode": "STANDARD"}
        if args.get("negative_keywords"):
            campaign["NegativeKeywords"] = {"Items": args["negative_keywords"]}
        if args.get("metrika_counter_ids"):
            campaign["TextCampaign"]["CounterIds"] = {"Items": list(args["metrika_counter_ids"])[:5]}
        if args.get("priority_goals"):
            campaign["TextCampaign"]["PriorityGoals"] = {
                "Items": [
                    {"GoalId": g["goal_id"], "Value": int(float(g["value"]) * 1_000_000), "Operation": "SET"}
                    for g in args["priority_goals"]
                ]
            }
        return campaign

    async def _create_campaign(self, args: dict) -> dict:
        from datetime import date as date_cls
        budget_micros = int(args["daily_budget"] * 1_000_000)
        start = args.get("start_date", date_cls.today().isoformat())
        strategy = args.get("strategy", "HIGHEST_POSITION")
        campaign_type = args.get("campaign_type", "search")

        # Build bidding strategy based on campaign type
        if campaign_type == "network":
            search_strategy = {"BiddingStrategyType": "SERVING_OFF"}
            # РСЯ requires auto-strategies with params
            weekly_budget = budget_micros * 7  # daily * 7
            bid_ceiling = args.get("bid_ceiling")
            if strategy == "WB_MAXIMUM_CLICKS" or strategy == "HIGHEST_POSITION":
                # Default РСЯ strategy: maximize clicks within weekly budget
                wb_params: Dict[str, Any] = {"WeeklySpendLimit": weekly_budget}
                if bid_ceiling:
                    wb_params["BidCeiling"] = int(bid_ceiling * 1_000_000)
                network_strategy = {
                    "BiddingStrategyType": "WB_MAXIMUM_CLICKS",
                    "WbMaximumClicks": wb_params,
                }
            elif strategy == "WB_MAXIMUM_CONVERSION_RATE":
                wb_params = {"WeeklySpendLimit": weekly_budget}
                if bid_ceiling:
                    wb_params["BidCeiling"] = int(bid_ceiling * 1_000_000)
                network_strategy = {
                    "BiddingStrategyType": "WB_MAXIMUM_CONVERSION_RATE",
                    "WbMaximumConversionRate": wb_params,
                }
            elif strategy == "AVERAGE_CPC":
                avg_cpc = int(args.get("average_cpc", 30) * 1_000_000)
                avg_params: Dict[str, Any] = {"AverageCpc": avg_cpc, "WeeklySpendLimit": weekly_budget}
                network_strategy = {
                    "BiddingStrategyType": "AVERAGE_CPC",
                    "AverageCpc": avg_params,
                }
            else:
                network_strategy = {"BiddingStrategyType": strategy}
        else:  # "search" (default)
            search_strategy = {"BiddingStrategyType": strategy}
            network_strategy = {"BiddingStrategyType": "SERVING_OFF"}

        campaign: Dict[str, Any] = {
            "Name": args["name"],
            "StartDate": start,
            "TextCampaign": {
                "BiddingStrategy": {
                    "Search": search_strategy,
                    "Network": network_strategy,
                },
            },
        }
        # DailyBudget is only compatible with manual strategies (Search)
        # Auto-strategies (WB_MAXIMUM_CLICKS etc.) use WeeklySpendLimit instead
        if campaign_type != "network":
            campaign["DailyBudget"] = {"Amount": budget_micros, "Mode": "STANDARD"}
        if args.get("negative_keywords"):
            campaign["NegativeKeywords"] = {"Items": args["negative_keywords"]}
        # Metrika counters are attached at TextCampaign.CounterIds (max 5).
        # Yandex auto-enables ADD_METRICA_TAG when counters are present.
        if args.get("metrika_counter_ids"):
            campaign["TextCampaign"]["CounterIds"] = {"Items": list(args["metrika_counter_ids"])[:5]}
        # Priority goals: list of {goal_id, value} dicts. Value in currency units → micros.
        if args.get("priority_goals"):
            campaign["TextCampaign"]["PriorityGoals"] = {
                "Items": [
                    {
                        "GoalId": g["goal_id"],
                        "Value": int(float(g["value"]) * 1_000_000),
                        "Operation": "SET",
                    }
                    for g in args["priority_goals"]
                ]
            }

        result = await self._call("campaigns", "add", {"Campaigns": [campaign]})
        add_results = result.get("AddResults", [])
        if add_results and "Id" in add_results[0]:
            cid = add_results[0]["Id"]
            # Apply geo targeting if specified
            if args.get("region_ids"):
                # Geo targeting is set at ad-group level in Yandex.Direct
                pass
            return {"success": True, "campaign_id": cid, "name": args["name"]}
        errors = add_results[0].get("Errors", []) if add_results else []
        return {"success": False, "errors": errors}

    async def _create_campaigns_bulk(self, args: dict) -> dict:
        """Batch-create campaigns. Yandex v5 lim: 10 per call → automatic chunking."""
        items = args["campaigns"]
        names = [c.get("name", "") for c in items]
        built = [self._build_campaign_dict(c) for c in items]
        per_item: List[Dict[str, Any]] = []
        for chunk in self._chunked(built, 10):
            result = await self._call("campaigns", "add", {"Campaigns": chunk})
            per_item.extend(self._parse_add_results(result.get("AddResults", [])))
        results = [
            {"name": names[i], "campaign_id": r.get("id"), "errors": r.get("errors", []), "warnings": r.get("warnings", [])}
            for i, r in enumerate(per_item)
        ]
        ok = [r for r in results if r["campaign_id"]]
        return {"success": len(ok) == len(items), "added": len(ok), "total": len(items), "results": results}

    async def _update_campaigns(self, args: dict) -> dict:
        campaign: Dict[str, Any] = {"Id": args["campaign_id"]}
        if args.get("name"):
            campaign["Name"] = args["name"]
        if args.get("daily_budget") is not None:
            campaign["DailyBudget"] = {
                "Amount": int(args["daily_budget"] * 1_000_000),
                "Mode": "STANDARD",
            }
        if args.get("negative_keywords") is not None:
            campaign["NegativeKeywords"] = {"Items": args["negative_keywords"]}
        if args.get("excluded_sites") is not None:
            campaign["ExcludedSites"] = {"Items": args["excluded_sites"]}

        # Update TextCampaign settings
        settings = args.get("settings")
        if settings:
            tc = campaign.setdefault("TextCampaign", {})
            tc["Settings"] = [{"Option": k, "Value": v} for k, v in settings.items()]

        # Update Metrika counters (replaces existing list)
        if args.get("metrika_counter_ids") is not None:
            tc = campaign.setdefault("TextCampaign", {})
            tc["CounterIds"] = {"Items": list(args["metrika_counter_ids"])[:5]}
        # Update priority goals (Operation=SET only, replaces all existing goals)
        if args.get("priority_goals") is not None:
            tc = campaign.setdefault("TextCampaign", {})
            tc["PriorityGoals"] = {
                "Items": [
                    {
                        "GoalId": g["goal_id"],
                        "Value": int(float(g["value"]) * 1_000_000),
                        "Operation": "SET",
                    }
                    for g in args["priority_goals"]
                ]
            }

        # Update bidding strategy if campaign_type or strategy specified
        campaign_type = args.get("campaign_type")
        strategy = args.get("strategy", "HIGHEST_POSITION")
        if campaign_type:
            if campaign_type == "network":
                search_strategy = {"BiddingStrategyType": "SERVING_OFF"}
                network_strategy = {"BiddingStrategyType": strategy}
            else:  # "search"
                search_strategy = {"BiddingStrategyType": strategy}
                network_strategy = {"BiddingStrategyType": "SERVING_OFF"}
            campaign["TextCampaign"] = {
                "BiddingStrategy": {
                    "Search": search_strategy,
                    "Network": network_strategy,
                },
            }

        result = await self._call("campaigns", "update", {"Campaigns": [campaign]})
        return {"success": True, "result": result}

    async def _campaign_action(self, args: dict) -> dict:
        action = args["_action"]
        ids = args["campaign_ids"]
        result = await self._call("campaigns", action, {"SelectionCriteria": {"Ids": ids}})
        key_map = {
            "delete": "DeleteResults", "suspend": "SuspendResults",
            "resume": "ResumeResults", "archive": "ArchiveResults",
            "unarchive": "UnarchiveResults",
        }
        parsed = self._unwrap_results(result, key_map.get(action, action.capitalize() + "Results"))
        return {
            "success": not parsed["errors"],
            "action": action,
            "ok_ids": parsed["ok_ids"],
            "errors": parsed["errors"],
            "warnings": parsed["warnings"],
        }

    # ═══════════════════════════════════════════════════════════════
    # AD GROUPS
    # ═══════════════════════════════════════════════════════════════

    def _reg_ad_groups(self):
        return {
            "yd_get_ad_groups": {
                "description": "List Yandex.Direct ad groups. Filter by campaign IDs or ad group IDs.",
                "handler": self._get_ad_groups,
                "parameters": {
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "description": "Filter by campaign IDs"},
                    "ad_group_ids": {"type": "array", "items": {"type": "integer"}, "description": "Filter by ad group IDs"},
                    "limit": {"type": "integer", "default": 100},
                },
            },
            "yd_create_ad_group": {
                "description": "Create a Yandex.Direct ad group in a campaign with geo targeting",
                "handler": self._create_ad_group,
                "parameters": {
                    "campaign_id": {"type": "integer", "required": True, "description": "Parent campaign ID"},
                    "name": {"type": "string", "required": True, "description": "Ad group name"},
                    "region_ids": {"type": "array", "items": {"type": "integer"}, "required": True, "description": "Geo region IDs (e.g. [225] Russia, [10174] UAE, [187] Ukraine)"},
                    "negative_keywords": {"type": "array", "items": {"type": "string"}, "description": "Ad group level negative keywords"},
                },
            },
            "yd_create_ad_groups": {
                "description": "Batch-create up to ~1000 Yandex.Direct ad groups per API call (chunked automatically). Each item: {name, campaign_id, region_ids, negative_keywords?}. Returns per-item ad_group_id in input order.",
                "handler": self._create_ad_groups_bulk,
                "parameters": {
                    "groups": {
                        "type": "array",
                        "required": True,
                        "items": {"type": "object"},
                        "description": "Array of ad group objects. Each: {name, campaign_id, region_ids: [int], negative_keywords?: [str]}",
                    },
                },
            },
            "yd_update_ad_group": {
                "description": "Update Yandex.Direct ad group (name, regions, negative keywords)",
                "handler": self._update_ad_group,
                "parameters": {
                    "ad_group_id": {"type": "integer", "required": True},
                    "name": {"type": "string"},
                    "region_ids": {"type": "array", "items": {"type": "integer"}},
                    "negative_keywords": {"type": "array", "items": {"type": "string"}},
                },
            },
            "yd_delete_ad_groups": {
                "description": "Delete Yandex.Direct ad groups by IDs",
                "handler": self._delete_ad_groups,
                "parameters": {
                    "ad_group_ids": {"type": "array", "items": {"type": "integer"}, "required": True},
                },
            },
        }

    async def _get_ad_groups(self, args: dict) -> dict:
        criteria: Dict[str, Any] = {}
        if args.get("campaign_ids"):
            criteria["CampaignIds"] = args["campaign_ids"]
        if args.get("ad_group_ids"):
            criteria["Ids"] = args["ad_group_ids"]
        params: Dict[str, Any] = {
            "SelectionCriteria": criteria,
            "FieldNames": ["Id", "Name", "CampaignId", "Status", "RegionIds", "NegativeKeywords"],
        }
        if args.get("limit"):
            params["Page"] = {"Limit": args["limit"]}
        result = await self._call("adgroups", "get", params)
        groups = result.get("AdGroups", [])
        return {"success": True, "count": len(groups), "ad_groups": groups}

    @staticmethod
    def _build_ad_group_dict(args: dict) -> Dict[str, Any]:
        group: Dict[str, Any] = {
            "Name": args["name"],
            "CampaignId": args["campaign_id"],
            "RegionIds": args["region_ids"],
        }
        if args.get("negative_keywords"):
            group["NegativeKeywords"] = {"Items": args["negative_keywords"]}
        return group

    async def _create_ad_group(self, args: dict) -> dict:
        group = self._build_ad_group_dict(args)
        result = await self._call("adgroups", "add", {"AdGroups": [group]})
        add_results = result.get("AddResults", [])
        if add_results and "Id" in add_results[0]:
            return {"success": True, "ad_group_id": add_results[0]["Id"], "name": args["name"]}
        errors = add_results[0].get("Errors", []) if add_results else []
        return {"success": False, "errors": errors}

    async def _create_ad_groups_bulk(self, args: dict) -> dict:
        items = args["groups"]
        names = [g.get("name", "") for g in items]
        built = [self._build_ad_group_dict(g) for g in items]
        per_item: List[Dict[str, Any]] = []
        for chunk in self._chunked(built, 1000):
            result = await self._call("adgroups", "add", {"AdGroups": chunk})
            per_item.extend(self._parse_add_results(result.get("AddResults", [])))
        results = [
            {"name": names[i], "ad_group_id": r.get("id"), "errors": r.get("errors", []), "warnings": r.get("warnings", [])}
            for i, r in enumerate(per_item)
        ]
        ok = [r for r in results if r["ad_group_id"]]
        return {"success": len(ok) == len(items), "added": len(ok), "total": len(items), "results": results}

    async def _update_ad_group(self, args: dict) -> dict:
        group: Dict[str, Any] = {"Id": args["ad_group_id"]}
        if args.get("name"):
            group["Name"] = args["name"]
        if args.get("region_ids"):
            group["RegionIds"] = args["region_ids"]
        if args.get("negative_keywords") is not None:
            group["NegativeKeywords"] = {"Items": args["negative_keywords"]}
        result = await self._call("adgroups", "update", {"AdGroups": [group]})
        return {"success": True, "result": result}

    async def _delete_ad_groups(self, args: dict) -> dict:
        """Удаляет AG каскадно: сначала ads + keywords, потом сами AG.

        Yandex Direct API не делает каскадного удаления для DRAFT-AG: если внутри
        есть ads или keywords, adgroups/delete молча отказывает (Errors в ответе).
        Здесь мы снимаем содержимое и затем удаляем сами AG, проверяя реальные
        результаты на каждом шаге.
        """
        ag_ids = args["ad_group_ids"]
        cascade: List[Dict[str, Any]] = []

        # 1) ads inside
        ads_resp = await self._call("ads", "get", {
            "SelectionCriteria": {"AdGroupIds": ag_ids},
            "FieldNames": ["Id"],
            "Page": {"Limit": 10000},
        })
        ad_ids = [a["Id"] for a in ads_resp.get("Ads", []) if "Id" in a]
        if ad_ids:
            ad_del = await self._call("ads", "delete", {"SelectionCriteria": {"Ids": ad_ids}})
            ad_parsed = self._unwrap_results(ad_del, "DeleteResults")
            cascade.append({
                "step": "ads",
                "deleted": len(ad_parsed["ok_ids"]),
                "errors": ad_parsed["errors"],
            })

        # 2) keywords inside
        kw_resp = await self._call("keywords", "get", {
            "SelectionCriteria": {"AdGroupIds": ag_ids},
            "FieldNames": ["Id"],
            "Page": {"Limit": 10000},
        })
        kw_ids = [k["Id"] for k in kw_resp.get("Keywords", []) if "Id" in k]
        if kw_ids:
            kw_del = await self._call("keywords", "delete", {"SelectionCriteria": {"Ids": kw_ids}})
            kw_parsed = self._unwrap_results(kw_del, "DeleteResults")
            cascade.append({
                "step": "keywords",
                "deleted": len(kw_parsed["ok_ids"]),
                "errors": kw_parsed["errors"],
            })

        # 3) the ad groups themselves
        ag_resp = await self._call("adgroups", "delete", {"SelectionCriteria": {"Ids": ag_ids}})
        ag_parsed = self._unwrap_results(ag_resp, "DeleteResults")
        return {
            "success": not ag_parsed["errors"],
            "deleted": ag_parsed["ok_ids"],
            "errors": ag_parsed["errors"],
            "warnings": ag_parsed["warnings"],
            "cascade": cascade,
        }

    # ═══════════════════════════════════════════════════════════════
    # ADS
    # ═══════════════════════════════════════════════════════════════

    def _reg_ads(self):
        return {
            "yd_get_ads": {
                "description": "List Yandex.Direct ads. Filter by ad group IDs, campaign IDs, or ad IDs.",
                "handler": self._get_ads,
                "parameters": {
                    "ad_group_ids": {"type": "array", "items": {"type": "integer"}},
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}},
                    "ad_ids": {"type": "array", "items": {"type": "integer"}},
                    "limit": {"type": "integer", "default": 100},
                },
            },
            "yd_create_text_ad": {
                "description": f"Create a Yandex.Direct text ad. Limits: Title1 {MAX_TITLE1} chars, Title2 {MAX_TITLE2} chars, Text {MAX_TEXT} chars.",
                "handler": self._create_text_ad,
                "parameters": {
                    "ad_group_id": {"type": "integer", "required": True, "description": "Parent ad group ID"},
                    "title1": {"type": "string", "required": True, "description": f"First title (max {MAX_TITLE1} chars)"},
                    "title2": {"type": "string", "required": True, "description": f"Second title (max {MAX_TITLE2} chars)"},
                    "text": {"type": "string", "required": True, "description": f"Ad text body (max {MAX_TEXT} chars)"},
                    "href": {"type": "string", "required": True, "description": "Destination URL"},
                    "display_url_path": {"type": "string", "description": "Optional display URL path"},
                    "sitelinks_set_id": {"type": "integer", "description": "Sitelinks set ID to attach"},
                    "callout_ids": {"type": "array", "items": {"type": "integer"}, "description": "Callout extension IDs"},
                },
            },
            "yd_create_text_ads": {
                "description": f"Batch-create up to ~100 Yandex.Direct text ads per API call (chunked automatically). Limits: Title1 {MAX_TITLE1}, Title2 {MAX_TITLE2}, Text {MAX_TEXT}.",
                "handler": self._create_text_ads_bulk,
                "parameters": {
                    "ads": {
                        "type": "array",
                        "required": True,
                        "items": {"type": "object"},
                        "description": "Array of ad objects. Each: {ad_group_id, title1, title2, text, href, display_url_path?, sitelinks_set_id?, callout_ids?: [int]}",
                    },
                },
            },
            "yd_update_ads": {
                "description": "Update Yandex.Direct text ad (title, text, href, etc.)",
                "handler": self._update_ads,
                "parameters": {
                    "ad_id": {"type": "integer", "required": True},
                    "title1": {"type": "string"},
                    "title2": {"type": "string"},
                    "text": {"type": "string"},
                    "href": {"type": "string"},
                    "sitelinks_set_id": {"type": "integer"},
                    "callout_ids": {"type": "array", "items": {"type": "integer"}, "description": "Callout extension IDs to attach (SET)"},
                    "remove_callout_ids": {"type": "array", "items": {"type": "integer"}, "description": "Callout extension IDs to remove from ad"},
                },
            },
            "yd_delete_ads": {
                "description": "Delete Yandex.Direct ads by IDs",
                "handler": self._ad_action,
                "parameters": {
                    "ad_ids": {"type": "array", "items": {"type": "integer"}, "required": True},
                    "_action": {"type": "string", "default": "delete"},
                },
            },
            "yd_moderate_ads": {
                "description": "Send Yandex.Direct ads for moderation",
                "handler": self._ad_action,
                "parameters": {
                    "ad_ids": {"type": "array", "items": {"type": "integer"}, "required": True},
                    "_action": {"type": "string", "default": "moderate"},
                },
            },
            "yd_suspend_ads": {
                "description": "Suspend Yandex.Direct ads",
                "handler": self._ad_action,
                "parameters": {
                    "ad_ids": {"type": "array", "items": {"type": "integer"}, "required": True},
                    "_action": {"type": "string", "default": "suspend"},
                },
            },
            "yd_resume_ads": {
                "description": "Resume suspended Yandex.Direct ads",
                "handler": self._ad_action,
                "parameters": {
                    "ad_ids": {"type": "array", "items": {"type": "integer"}, "required": True},
                    "_action": {"type": "string", "default": "resume"},
                },
            },
        }

    async def _get_ads(self, args: dict) -> dict:
        criteria: Dict[str, Any] = {}
        if args.get("ad_ids"):
            criteria["Ids"] = args["ad_ids"]
        if args.get("ad_group_ids"):
            criteria["AdGroupIds"] = args["ad_group_ids"]
        if args.get("campaign_ids"):
            criteria["CampaignIds"] = args["campaign_ids"]
        params: Dict[str, Any] = {
            "SelectionCriteria": criteria,
            "FieldNames": ["Id", "AdGroupId", "CampaignId", "Status", "State", "StatusClarification"],
            "TextAdFieldNames": ["Title", "Title2", "Text", "Href", "DisplayUrlPath", "SitelinkSetId", "AdExtensions"],
        }
        if args.get("limit"):
            params["Page"] = {"Limit": args["limit"]}
        result = await self._call("ads", "get", params)
        ads = result.get("Ads", [])
        return {"success": True, "count": len(ads), "ads": ads}

    @staticmethod
    def _build_text_ad_dict(args: dict) -> Dict[str, Any]:
        text_ad: Dict[str, Any] = {
            "Title": args["title1"][:MAX_TITLE1],
            "Title2": args["title2"][:MAX_TITLE2],
            "Text": args["text"][:MAX_TEXT],
            "Href": args["href"],
        }
        if args.get("display_url_path"):
            text_ad["DisplayUrlPath"] = args["display_url_path"]
        if args.get("sitelinks_set_id"):
            text_ad["SitelinkSetId"] = args["sitelinks_set_id"]
        if args.get("callout_ids"):
            text_ad["AdExtensionIds"] = args["callout_ids"]
        return {"AdGroupId": args["ad_group_id"], "TextAd": text_ad}

    async def _create_text_ad(self, args: dict) -> dict:
        ad = self._build_text_ad_dict(args)
        result = await self._call("ads", "add", {"Ads": [ad]})
        add_results = result.get("AddResults", [])
        if add_results and "Id" in add_results[0]:
            return {"success": True, "ad_id": add_results[0]["Id"]}
        errors = add_results[0].get("Errors", []) if add_results else []
        return {"success": False, "errors": errors}

    async def _create_text_ads_bulk(self, args: dict) -> dict:
        items = args["ads"]
        built = [self._build_text_ad_dict(a) for a in items]
        per_item: List[Dict[str, Any]] = []
        for chunk in self._chunked(built, 100):
            result = await self._call("ads", "add", {"Ads": chunk})
            per_item.extend(self._parse_add_results(result.get("AddResults", [])))
        results = [
            {"ad_group_id": items[i]["ad_group_id"], "ad_id": r.get("id"), "errors": r.get("errors", []), "warnings": r.get("warnings", [])}
            for i, r in enumerate(per_item)
        ]
        ok = [r for r in results if r["ad_id"]]
        return {"success": len(ok) == len(items), "added": len(ok), "total": len(items), "results": results}

    async def _update_ads(self, args: dict) -> dict:
        text_ad: Dict[str, Any] = {}
        if args.get("title1"):
            text_ad["Title"] = args["title1"][:MAX_TITLE1]
        if args.get("title2"):
            text_ad["Title2"] = args["title2"][:MAX_TITLE2]
        if args.get("text"):
            text_ad["Text"] = args["text"][:MAX_TEXT]
        if args.get("href"):
            text_ad["Href"] = args["href"]
        if args.get("sitelinks_set_id"):
            text_ad["SitelinkSetId"] = args["sitelinks_set_id"]
        if args.get("callout_ids"):
            text_ad["CalloutSetting"] = {
                "AdExtensions": [
                    {"AdExtensionId": cid, "Operation": "SET"}
                    for cid in args["callout_ids"]
                ]
            }
        if args.get("remove_callout_ids"):
            setting = text_ad.get("CalloutSetting", {"AdExtensions": []})
            setting["AdExtensions"].extend([
                {"AdExtensionId": cid, "Operation": "REMOVE"}
                for cid in args["remove_callout_ids"]
            ])
            text_ad["CalloutSetting"] = setting

        ad: Dict[str, Any] = {"Id": args["ad_id"]}
        if text_ad:
            ad["TextAd"] = text_ad

        result = await self._call("ads", "update", {"Ads": [ad]})
        return {"success": True, "result": result}

    async def _ad_action(self, args: dict) -> dict:
        action = args["_action"]
        ids = args["ad_ids"]
        result = await self._call("ads", action, {"SelectionCriteria": {"Ids": ids}})
        key_map = {
            "delete": "DeleteResults", "suspend": "SuspendResults",
            "resume": "ResumeResults", "moderate": "ModerateResults",
            "archive": "ArchiveResults", "unarchive": "UnarchiveResults",
        }
        parsed = self._unwrap_results(result, key_map.get(action, action.capitalize() + "Results"))
        return {
            "success": not parsed["errors"],
            "action": action,
            "ok_ids": parsed["ok_ids"],
            "errors": parsed["errors"],
            "warnings": parsed["warnings"],
        }

    # ═══════════════════════════════════════════════════════════════
    # KEYWORDS
    # ═══════════════════════════════════════════════════════════════

    def _reg_keywords(self):
        return {
            "yd_get_keywords": {
                "description": "List Yandex.Direct keywords. Filter by ad group IDs, campaign IDs, or keyword IDs.",
                "handler": self._get_keywords,
                "parameters": {
                    "ad_group_ids": {"type": "array", "items": {"type": "integer"}},
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}},
                    "keyword_ids": {"type": "array", "items": {"type": "integer"}},
                    "limit": {"type": "integer", "default": 500},
                },
            },
            "yd_add_keywords": {
                "description": "Add keywords to a Yandex.Direct ad group. Supports Yandex keyword operators: quotes for exact, ! for forced form, + for stop-words, - for negatives.",
                "handler": self._add_keywords,
                "parameters": {
                    "ad_group_id": {"type": "integer", "required": True},
                    "keywords": {"type": "array", "items": {"type": "string"}, "required": True, "description": "Keyword phrases to add"},
                    "bids": {"type": "array", "items": {"type": "integer"}, "description": "Bid amounts in micros, same order as keywords (optional)"},
                },
            },
            "yd_add_keywords_bulk": {
                "description": "Batch-add up to ~1000 keywords per API call across DIFFERENT ad groups (chunked automatically). Use yd_add_keywords for a single ad group.",
                "handler": self._add_keywords_bulk,
                "parameters": {
                    "items": {
                        "type": "array",
                        "required": True,
                        "items": {"type": "object"},
                        "description": "Array of keyword objects. Each: {ad_group_id, keyword, bid?: int (micros)}",
                    },
                },
            },
            "yd_update_keywords": {
                "description": "Update Yandex.Direct keyword phrases",
                "handler": self._update_keywords,
                "parameters": {
                    "updates": {"type": "array", "required": True, "description": "List of {id, keyword} objects"},
                },
            },
            "yd_delete_keywords": {
                "description": "Delete Yandex.Direct keywords by IDs",
                "handler": self._delete_keywords,
                "parameters": {
                    "keyword_ids": {"type": "array", "items": {"type": "integer"}, "required": True},
                },
            },
            "yd_update_autotargeting": {
                "description": "Update autotargeting settings for ad groups. Manages categories (Exact, Narrow, Broader, Accessory, Alternative) and brand options (WithoutBrands, WithAdvertiserBrand, WithCompetitorsBrand). Pass autotargeting keyword IDs (---autotargeting).",
                "handler": self._update_autotargeting,
                "parameters": {
                    "keyword_ids": {"type": "array", "items": {"type": "integer"}, "required": True, "description": "Autotargeting keyword IDs (the ---autotargeting entries)"},
                    "categories": {"type": "object", "description": "Categories to set: {Exact: true/false, Narrow: true/false, Broader: true/false, Accessory: true/false, Alternative: true/false}"},
                    "brand_options": {"type": "object", "description": "Brand options: {WithoutBrands: true/false, WithAdvertiserBrand: true/false, WithCompetitorsBrand: true/false}"},
                },
            },
        }

    async def _get_keywords(self, args: dict) -> dict:
        criteria: Dict[str, Any] = {}
        if args.get("keyword_ids"):
            criteria["Ids"] = args["keyword_ids"]
        if args.get("ad_group_ids"):
            criteria["AdGroupIds"] = args["ad_group_ids"]
        if args.get("campaign_ids"):
            criteria["CampaignIds"] = args["campaign_ids"]
        params: Dict[str, Any] = {
            "SelectionCriteria": criteria,
            "FieldNames": ["Id", "Keyword", "AdGroupId", "CampaignId", "Status", "State", "Bid", "ContextBid", "AutotargetingCategories"],
        }
        if args.get("limit"):
            params["Page"] = {"Limit": args["limit"]}
        result = await self._call("keywords", "get", params)
        kws = result.get("Keywords", [])
        return {"success": True, "count": len(kws), "keywords": kws}

    async def _add_keywords(self, args: dict) -> dict:
        items = []
        bids = args.get("bids", [])
        for i, kw in enumerate(args["keywords"]):
            item: Dict[str, Any] = {"Keyword": kw, "AdGroupId": args["ad_group_id"]}
            if i < len(bids):
                item["Bid"] = bids[i]
            items.append(item)
        # Yandex v5 limit: 1000 keywords per call → chunk automatically
        per_item: List[Dict[str, Any]] = []
        for chunk in self._chunked(items, 1000):
            result = await self._call("keywords", "add", {"Keywords": chunk})
            per_item.extend(self._parse_add_results(result.get("AddResults", [])))
        ids = [r["id"] for r in per_item if r.get("id")]
        errors = [r["errors"] for r in per_item if r.get("errors")]
        return {"success": True, "added_ids": ids, "count": len(ids), "errors": errors}

    async def _add_keywords_bulk(self, args: dict) -> dict:
        items = args["items"]
        built: List[Dict[str, Any]] = []
        for it in items:
            entry: Dict[str, Any] = {"Keyword": it["keyword"], "AdGroupId": it["ad_group_id"]}
            if it.get("bid") is not None:
                entry["Bid"] = it["bid"]
            built.append(entry)
        per_item: List[Dict[str, Any]] = []
        for chunk in self._chunked(built, 1000):
            result = await self._call("keywords", "add", {"Keywords": chunk})
            per_item.extend(self._parse_add_results(result.get("AddResults", [])))
        results = [
            {"ad_group_id": items[i]["ad_group_id"], "keyword": items[i]["keyword"], "keyword_id": r.get("id"), "errors": r.get("errors", []), "warnings": r.get("warnings", [])}
            for i, r in enumerate(per_item)
        ]
        ok = [r for r in results if r["keyword_id"]]
        return {"success": len(ok) == len(items), "added": len(ok), "total": len(items), "results": results}

    async def _update_keywords(self, args: dict) -> dict:
        items = [{"Id": u["id"], "Keyword": u["keyword"]} for u in args["updates"]]
        result = await self._call("keywords", "update", {"Keywords": items})
        return {"success": True, "result": result}

    async def _delete_keywords(self, args: dict) -> dict:
        result = await self._call("keywords", "delete", {"SelectionCriteria": {"Ids": args["keyword_ids"]}})
        parsed = self._unwrap_results(result, "DeleteResults")
        return {
            "success": not parsed["errors"],
            "deleted": parsed["ok_ids"],
            "errors": parsed["errors"],
            "warnings": parsed["warnings"],
        }

    async def _update_autotargeting(self, args: dict) -> dict:
        keyword_ids = args["keyword_ids"]
        categories = args.get("categories", {})
        brand_options = args.get("brand_options", {})

        items = []
        for kid in keyword_ids:
            item: Dict[str, Any] = {"Id": kid, "Keyword": "---autotargeting"}
            settings: Dict[str, Any] = {}
            if categories:
                cat: Dict[str, str] = {}
                for key in ("Exact", "Narrow", "Alternative", "Accessory", "Broader"):
                    if key in categories:
                        cat[key] = "YES" if categories[key] else "NO"
                settings["Categories"] = cat
            if brand_options:
                bo: Dict[str, str] = {}
                for key in ("WithoutBrands", "WithAdvertiserBrand", "WithCompetitorsBrand"):
                    if key in brand_options:
                        bo[key] = "YES" if brand_options[key] else "NO"
                settings["BrandOptions"] = bo
            if settings:
                item["AutotargetingSettings"] = settings
            items.append(item)

        result = await self._call("keywords", "update", {"Keywords": items})
        return {"success": True, "updated": len(items), "result": result}

    # ═══════════════════════════════════════════════════════════════
    # KEYWORD BIDS
    # ═══════════════════════════════════════════════════════════════

    def _reg_bids(self):
        return {
            "yd_get_keyword_bids": {
                "description": "Get current bids for Yandex.Direct keywords",
                "handler": self._get_keyword_bids,
                "parameters": {
                    "keyword_ids": {"type": "array", "items": {"type": "integer"}, "description": "Keyword IDs"},
                    "ad_group_ids": {"type": "array", "items": {"type": "integer"}, "description": "Ad group IDs"},
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "description": "Campaign IDs"},
                },
            },
            "yd_set_keyword_bids": {
                "description": "Set bids for Yandex.Direct keywords. Amounts in campaign currency units (auto-converted to micros).",
                "handler": self._set_keyword_bids,
                "parameters": {
                    "bids": {"type": "array", "required": True, "description": "List of {keyword_id, bid} objects. bid is in currency units."},
                },
            },
        }

    async def _get_keyword_bids(self, args: dict) -> dict:
        criteria: Dict[str, Any] = {}
        if args.get("keyword_ids"):
            criteria["Ids"] = args["keyword_ids"]
        if args.get("ad_group_ids"):
            criteria["AdGroupIds"] = args["ad_group_ids"]
        if args.get("campaign_ids"):
            criteria["CampaignIds"] = args["campaign_ids"]
        result = await self._call("keywordbids", "get", {
            "SelectionCriteria": criteria,
            "FieldNames": ["KeywordId", "AdGroupId", "CampaignId", "Bid", "ContextBid",
                           "SearchPrices", "ContextCoverage"],
        })
        bids = result.get("KeywordBids", [])
        return {"success": True, "count": len(bids), "keyword_bids": bids}

    async def _set_keyword_bids(self, args: dict) -> dict:
        items = []
        for b in args["bids"]:
            item: Dict[str, Any] = {"KeywordId": b["keyword_id"]}
            if "search_bid" in b:
                item["SearchBid"] = int(b["search_bid"] * 1_000_000)
            elif "bid" in b:
                item["SearchBid"] = int(b["bid"] * 1_000_000)
            if "network_bid" in b:
                item["NetworkBid"] = int(b["network_bid"] * 1_000_000)
            if "strategy_priority" in b:
                item["StrategyPriority"] = b["strategy_priority"]
            items.append(item)
        result = await self._call("keywordbids", "set", {"KeywordBids": items})
        return {"success": True, "result": result}

    # ═══════════════════════════════════════════════════════════════
    # EXTENSIONS (SITELINKS + CALLOUTS)
    # ═══════════════════════════════════════════════════════════════

    def _reg_extensions(self):
        return {
            "yd_create_sitelinks": {
                "description": f"Create a Yandex.Direct sitelinks set (max {MAX_SITELINKS_PER_SET} links, title max {MAX_SITELINK_TITLE} chars)",
                "handler": self._create_sitelinks,
                "parameters": {
                    "sitelinks": {"type": "array", "required": True, "description": "List of {title, href, description?} objects"},
                },
            },
            "yd_get_sitelinks": {
                "description": "Get Yandex.Direct sitelinks sets",
                "handler": self._get_sitelinks,
                "parameters": {
                    "sitelink_set_ids": {"type": "array", "items": {"type": "integer"}, "description": "Sitelink set IDs to retrieve"},
                },
            },
            "yd_delete_sitelinks": {
                "description": "Delete Yandex.Direct sitelinks sets by IDs",
                "handler": self._delete_sitelinks,
                "parameters": {
                    "sitelink_set_ids": {"type": "array", "items": {"type": "integer"}, "required": True},
                },
            },
            "yd_create_callouts": {
                "description": f"Create Yandex.Direct callout extensions (max {MAX_CALLOUT} chars each)",
                "handler": self._create_callouts,
                "parameters": {
                    "callout_texts": {"type": "array", "items": {"type": "string"}, "required": True, "description": "Callout texts"},
                },
            },
            "yd_get_ad_extensions": {
                "description": "Get Yandex.Direct ad extensions (callouts). Returns Associated field showing if linked to any ad.",
                "handler": self._get_ad_extensions,
                "parameters": {
                    "extension_ids": {"type": "array", "items": {"type": "integer"}, "description": "Extension IDs"},
                    "types": {"type": "array", "items": {"type": "string"}, "description": "Extension types: CALLOUT, etc."},
                },
            },
            "yd_delete_extensions": {
                "description": "Delete Yandex.Direct ad extensions (callouts) by IDs. Extensions must be unassigned from all ads first (use yd_update_ads with remove_callout_ids).",
                "handler": self._delete_extensions,
                "parameters": {
                    "extension_ids": {"type": "array", "items": {"type": "integer"}, "required": True, "description": "Extension IDs to delete (max 10000)"},
                },
            },
        }

    async def _create_sitelinks(self, args: dict) -> dict:
        items = []
        for sl in args["sitelinks"][:MAX_SITELINKS_PER_SET]:
            link: Dict[str, Any] = {
                "Title": sl["title"][:MAX_SITELINK_TITLE],
                "Href": sl["href"],
            }
            if sl.get("description"):
                link["Description"] = sl["description"]
            items.append(link)
        result = await self._call("sitelinks", "add", {
            "SitelinksSets": [{"Sitelinks": items}],
        })
        add_results = result.get("AddResults", [])
        if add_results and "Id" in add_results[0]:
            return {"success": True, "sitelinks_set_id": add_results[0]["Id"], "count": len(items)}
        errors = add_results[0].get("Errors", []) if add_results else []
        return {"success": False, "errors": errors}

    async def _get_sitelinks(self, args: dict) -> dict:
        criteria: Dict[str, Any] = {}
        if args.get("sitelink_set_ids"):
            criteria["Ids"] = args["sitelink_set_ids"]
        result = await self._call("sitelinks", "get", {
            "SelectionCriteria": criteria,
            "FieldNames": ["Id", "Sitelinks"],
        })
        sets = result.get("SitelinksSets", [])
        return {"success": True, "count": len(sets), "sitelinks_sets": sets}

    async def _delete_sitelinks(self, args: dict) -> dict:
        result = await self._call("sitelinks", "delete", {
            "SelectionCriteria": {"Ids": args["sitelink_set_ids"]},
        })
        parsed = self._unwrap_results(result, "DeleteResults")
        return {
            "success": not parsed["errors"],
            "deleted": parsed["ok_ids"],
            "errors": parsed["errors"],
            "warnings": parsed["warnings"],
        }

    async def _create_callouts(self, args: dict) -> dict:
        items = [{"Callout": {"CalloutText": t[:MAX_CALLOUT]}} for t in args["callout_texts"]]
        result = await self._call("adextensions", "add", {"AdExtensions": items})
        add_results = result.get("AddResults", [])
        ids = [r["Id"] for r in add_results if "Id" in r]
        return {"success": True, "callout_ids": ids, "count": len(ids)}

    async def _get_ad_extensions(self, args: dict) -> dict:
        criteria: Dict[str, Any] = {}
        if args.get("extension_ids"):
            criteria["Ids"] = args["extension_ids"]
        if args.get("types"):
            criteria["Types"] = args["types"]
        result = await self._call("adextensions", "get", {
            "SelectionCriteria": criteria,
            "FieldNames": ["Id", "Type", "Status", "Associated"],
            "CalloutFieldNames": ["CalloutText"],
        })
        exts = result.get("AdExtensions", [])
        return {"success": True, "count": len(exts), "ad_extensions": exts}

    async def _delete_extensions(self, args: dict) -> dict:
        result = await self._call("adextensions", "delete", {
            "SelectionCriteria": {"Ids": args["extension_ids"]},
        })
        parsed = self._unwrap_results(result, "DeleteResults")
        return {
            "success": not parsed["errors"],
            "deleted": parsed["ok_ids"],
            "errors": parsed["errors"],
            "warnings": parsed["warnings"],
        }

    # ═══════════════════════════════════════════════════════════════
    # DICTIONARIES
    # ═══════════════════════════════════════════════════════════════

    def _reg_dictionaries(self):
        return {
            "yd_get_regions": {
                "description": "Get Yandex.Direct geo regions dictionary. Returns all regions with IDs, names, types, and parent IDs for geo targeting.",
                "handler": self._get_regions,
                "parameters": {},
            },
            "yd_get_dictionaries": {
                "description": "Get Yandex.Direct reference dictionaries: GeoRegions, Currencies, MetroStations, TimeZones, Constants, AdCategories, OperationSystemVersions, SupplySidePlatforms, Interests",
                "handler": self._get_dictionaries,
                "parameters": {
                    "dictionary_names": {"type": "array", "items": {"type": "string"}, "required": True, "description": "Dictionary names to retrieve"},
                },
            },
        }

    async def _get_regions(self, args: dict) -> dict:
        result = await self._call("dictionaries", "get", {
            "DictionaryNames": ["GeoRegions"],
        })
        regions = result.get("GeoRegions", [])
        return {"success": True, "count": len(regions), "regions": regions}

    async def _get_dictionaries(self, args: dict) -> dict:
        result = await self._call("dictionaries", "get", {
            "DictionaryNames": args["dictionary_names"],
        })
        return {"success": True, "dictionaries": result}

    # ═══════════════════════════════════════════════════════════════
    # WORDSTAT (via API v4)
    # ═══════════════════════════════════════════════════════════════

    def _reg_wordstat(self):
        return {
            "yd_wordstat_report": {
                "description": "Get Yandex Wordstat keyword statistics: search volumes and related phrases. Uses API v4. Handles the full async flow: create report → poll → get results → cleanup.",
                "handler": self._wordstat_report,
                "parameters": {
                    "phrases": {"type": "array", "items": {"type": "string"}, "required": True, "description": "Keywords to research (max 10 phrases)"},
                    "region_ids": {"type": "array", "items": {"type": "integer"}, "description": "Geo region IDs (e.g. [225] Russia). Default: all regions."},
                },
            },
        }

    async def _wordstat_report(self, args: dict) -> dict:
        phrases = args["phrases"][:10]
        param: Dict[str, Any] = {"Phrases": phrases}
        if args.get("region_ids"):
            param["GeoID"] = args["region_ids"]

        # Step 1: Create report
        report_id = await self._call_v4("CreateNewWordstatReport", param)

        # Step 2: Poll until ready (max 60 seconds)
        ready = False
        for _ in range(30):
            await asyncio.sleep(2)
            report_list = await self._call_v4("GetWordstatReportList")
            if isinstance(report_list, list):
                for r in report_list:
                    if r.get("ReportID") == report_id and r.get("StatusReport") == "Done":
                        ready = True
                        break
            if ready:
                break

        if not ready:
            return {"success": False, "error": "Wordstat report not ready after 60 seconds", "report_id": report_id}

        # Step 3: Get results
        report_data = await self._call_v4("GetWordstatReport", report_id)

        # Step 4: Cleanup
        try:
            await self._call_v4("DeleteWordstatReport", report_id)
        except Exception:
            pass

        # Format results
        results = []
        if isinstance(report_data, list):
            for item in report_data:
                phrase_data = {
                    "phrase": item.get("Phrase", ""),
                    "searched_with": item.get("SearchedWith", []),
                    "searched_also": item.get("SearchedAlso", []),
                }
                results.append(phrase_data)

        return {"success": True, "count": len(results), "wordstat": results}

    # ═══════════════════════════════════════════════════════════════
    # NEGATIVE KEYWORD SHARED SETS
    # ═══════════════════════════════════════════════════════════════

    def _reg_negative_keywords(self):
        return {
            "yd_get_negative_keyword_sets": {
                "description": "Get Yandex.Direct negative keyword shared sets",
                "handler": self._get_neg_kw_sets,
                "parameters": {
                    "set_ids": {"type": "array", "items": {"type": "integer"}, "description": "Filter by set IDs"},
                },
            },
            "yd_create_negative_keyword_set": {
                "description": "Create a Yandex.Direct negative keyword shared set",
                "handler": self._create_neg_kw_set,
                "parameters": {
                    "name": {"type": "string", "required": True, "description": "Set name"},
                    "negative_keywords": {"type": "array", "items": {"type": "string"}, "required": True, "description": "Negative keyword phrases"},
                },
            },
        }

    async def _get_neg_kw_sets(self, args: dict) -> dict:
        criteria: Dict[str, Any] = {}
        if args.get("set_ids"):
            criteria["Ids"] = args["set_ids"]
        result = await self._call("negativekeywordsharedsets", "get", {
            "SelectionCriteria": criteria,
            "FieldNames": ["Id", "Name", "NegativeKeywords"],
        })
        sets = result.get("NegativeKeywordSharedSets", [])
        return {"success": True, "count": len(sets), "sets": sets}

    async def _create_neg_kw_set(self, args: dict) -> dict:
        result = await self._call("negativekeywordsharedsets", "add", {
            "NegativeKeywordSharedSets": [{
                "Name": args["name"],
                "NegativeKeywords": args["negative_keywords"],
            }],
        })
        add_results = result.get("AddResults", [])
        if add_results and "Id" in add_results[0]:
            return {"success": True, "set_id": add_results[0]["Id"], "name": args["name"]}
        errors = add_results[0].get("Errors", []) if add_results else []
        return {"success": False, "errors": errors}

    # ═══════════════════════════════════════════════════════════════
    # CHANGES
    # ═══════════════════════════════════════════════════════════════

    def _reg_changes(self):
        return {
            "yd_check_changes": {
                "description": "Check recent changes in Yandex.Direct campaigns, ad groups, ads, keywords since a given timestamp",
                "handler": self._check_changes,
                "parameters": {
                    "timestamp": {"type": "string", "required": True, "description": "ISO timestamp to check changes since (e.g. 2026-03-01T00:00:00Z)"},
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "description": "Campaign IDs to check (optional, checks all if omitted)"},
                    "field_names": {"type": "array", "items": {"type": "string"}, "description": "What to check: CampaignIds, AdGroupIds, AdIds, KeywordIds"},
                },
            },
        }

    async def _check_changes(self, args: dict) -> dict:
        params: Dict[str, Any] = {
            "Timestamp": args["timestamp"],
        }
        if args.get("campaign_ids"):
            params["CampaignIds"] = args["campaign_ids"]
        if args.get("field_names"):
            params["FieldNames"] = args["field_names"]
        else:
            params["FieldNames"] = ["CampaignIds", "AdGroupIds", "AdIds"]
        result = await self._call("changes", "check", params)
        return {"success": True, "changes": result}

    # ═══════════════════════════════════════════════════════════════
    # REPORTS
    # ═══════════════════════════════════════════════════════════════

    def _reg_reports(self):
        return {
            "yd_search_query_report": {
                "description": "Get search query performance report — actual queries + the triggering Criterion (full keyword phrase with operators and embedded AG minuses), CriterionType (KEYWORD/AUTOTARGETING) and MatchType (KEYWORD = matched literally / SYNONYM = matched as synonym). Note: MatchedKeyword field exists in API but is always empty for this report — use Criterion instead. Use this to spot which positive keyword leaks garbage so you can decide between adding a negative or pausing/downgrading the leaking keyword.",
                "handler": self._search_query_report,
                "parameters": {
                    "date_from": {"type": "string", "required": True, "description": "Start date YYYY-MM-DD"},
                    "date_to": {"type": "string", "required": True, "description": "End date YYYY-MM-DD"},
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "description": "Filter by campaign IDs (optional)"},
                },
            },
            "yd_campaign_performance_report": {
                "description": "Get campaign performance report — impressions, clicks, cost, conversions by campaign",
                "handler": self._campaign_performance_report,
                "parameters": {
                    "date_from": {"type": "string", "required": True, "description": "Start date YYYY-MM-DD"},
                    "date_to": {"type": "string", "required": True, "description": "End date YYYY-MM-DD"},
                    "campaign_ids": {"type": "array", "items": {"type": "integer"}, "description": "Filter by campaign IDs (optional)"},
                },
            },
            "yd_custom_report": {
                "description": "Run a custom Yandex.Direct report with arbitrary fields and report type",
                "handler": self._custom_report,
                "parameters": {
                    "report_type": {"type": "string", "required": True, "description": "SEARCH_QUERY_PERFORMANCE_REPORT, CAMPAIGN_PERFORMANCE_REPORT, AD_PERFORMANCE_REPORT, ADGROUP_PERFORMANCE_REPORT, CRITERIA_PERFORMANCE_REPORT, etc."},
                    "field_names": {"type": "array", "items": {"type": "string"}, "required": True, "description": "Fields: CampaignName, AdGroupName, Query, Impressions, Clicks, Cost, Device, LocationOfPresenceName, Date, etc."},
                    "date_from": {"type": "string", "required": True, "description": "Start date YYYY-MM-DD"},
                    "date_to": {"type": "string", "required": True, "description": "End date YYYY-MM-DD"},
                    "filter": {"type": "object", "description": "Optional filter: {Field, Operator, Values}"},
                },
            },
        }

    def _parse_tsv(self, tsv_text: str) -> List[Dict[str, str]]:
        """Parse TSV report into list of dicts."""
        lines = tsv_text.strip().split("\n")
        if len(lines) < 2:
            return []
        headers = lines[0].split("\t")
        rows = []
        for line in lines[1:]:
            if not line.strip():
                continue
            values = line.split("\t")
            rows.append(dict(zip(headers, values)))
        return rows

    async def _search_query_report(self, args: dict) -> dict:
        report_params = {
            "SelectionCriteria": {
                "DateFrom": args["date_from"],
                "DateTo": args["date_to"],
            },
            "FieldNames": [
                "CampaignName", "AdGroupName",
                "Criterion", "CriterionType", "MatchType",
                "Query",
                "Impressions", "Clicks", "Cost", "Ctr",
            ],
            "ReportName": f"SearchQueryReport_{args['date_from']}_{args['date_to']}_{int(time.time() * 1000)}",
            "ReportType": "SEARCH_QUERY_PERFORMANCE_REPORT",
            "DateRangeType": "CUSTOM_DATE",
            "Format": "TSV",
            "IncludeVAT": "YES",
        }
        if args.get("campaign_ids"):
            report_params["SelectionCriteria"]["Filter"] = [{
                "Field": "CampaignId",
                "Operator": "IN",
                "Values": [str(cid) for cid in args["campaign_ids"]],
            }]

        tsv = await asyncio.to_thread(self.api.call_report, report_params)
        rows = self._parse_tsv(tsv)
        return {"success": True, "rows": rows, "total": len(rows)}

    async def _campaign_performance_report(self, args: dict) -> dict:
        report_params = {
            "SelectionCriteria": {
                "DateFrom": args["date_from"],
                "DateTo": args["date_to"],
            },
            "FieldNames": [
                "Date", "CampaignName", "CampaignId",
                "Impressions", "Clicks", "Cost", "Ctr",
                "AvgCpc", "Conversions", "CostPerConversion",
            ],
            "ReportName": f"CampaignReport_{args['date_from']}_{args['date_to']}",
            "ReportType": "CAMPAIGN_PERFORMANCE_REPORT",
            "DateRangeType": "CUSTOM_DATE",
            "Format": "TSV",
            "IncludeVAT": "YES",
        }
        if args.get("campaign_ids"):
            report_params["SelectionCriteria"]["Filter"] = [{
                "Field": "CampaignId",
                "Operator": "IN",
                "Values": [str(cid) for cid in args["campaign_ids"]],
            }]

        tsv = await asyncio.to_thread(self.api.call_report, report_params)
        rows = self._parse_tsv(tsv)
        return {"success": True, "rows": rows, "total": len(rows)}

    async def _custom_report(self, args: dict) -> dict:
        report_params = {
            "SelectionCriteria": {
                "DateFrom": args["date_from"],
                "DateTo": args["date_to"],
            },
            "FieldNames": args["field_names"],
            "ReportName": f"CustomReport_{args['date_from']}_{args['date_to']}",
            "ReportType": args["report_type"],
            "DateRangeType": "CUSTOM_DATE",
            "Format": "TSV",
            "IncludeVAT": "YES",
        }
        if args.get("filter"):
            report_params["SelectionCriteria"]["Filter"] = [args["filter"]]

        tsv = await asyncio.to_thread(self.api.call_report, report_params)
        rows = self._parse_tsv(tsv)
        return {"success": True, "rows": rows, "total": len(rows)}
