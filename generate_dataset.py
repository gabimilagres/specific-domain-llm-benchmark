"""
Gerador de dataset sintético de registros financeiros para benchmark.

Gera ~3000 linhas de registros financeiros realistas e 200 questões
com gabaritos determinísticos para avaliação de LLMs.
"""

import json
import os
import random
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Tuple, Optional

SEED = 42

# ==========================================================================
# Definição das empresas fictícias
# ==========================================================================

COMPANY_PROFILES = [
    {
        "name": "Meridian Technologies Inc.",
        "ticker": "MRDN",
        "sector": "Technology",
        "description": "A leading provider of enterprise cloud computing solutions and AI-powered analytics platforms, serving Fortune 500 clients across North America and Europe.",
        "segments": ["Cloud Platform", "Data Analytics", "Professional Services"],
        "segment_shares": [0.55, 0.30, 0.15],
        "base_revenue": 1200,
        "growth_rate": 0.18,
        "gross_margin": 0.68,
        "opex_ratio": 0.35,
        "seasonality": [0.22, 0.24, 0.26, 0.28],
    },
    {
        "name": "Pacific Coast Energy Corp.",
        "ticker": "PCEC",
        "sector": "Energy",
        "description": "An integrated energy company engaged in exploration, production, and distribution of natural gas and renewable energy resources along the Pacific Northwest.",
        "segments": ["Natural Gas", "Renewables", "Distribution"],
        "segment_shares": [0.50, 0.25, 0.25],
        "base_revenue": 3400,
        "growth_rate": 0.05,
        "gross_margin": 0.42,
        "opex_ratio": 0.22,
        "seasonality": [0.28, 0.20, 0.22, 0.30],
    },
    {
        "name": "Hartwell Consumer Brands",
        "ticker": "HCBR",
        "sector": "Consumer Goods",
        "description": "A diversified consumer products company with a portfolio of household, personal care, and food brands distributed across 45 countries worldwide.",
        "segments": ["Household Products", "Personal Care", "Food & Beverage"],
        "segment_shares": [0.40, 0.35, 0.25],
        "base_revenue": 2100,
        "growth_rate": 0.06,
        "gross_margin": 0.52,
        "opex_ratio": 0.28,
        "seasonality": [0.23, 0.24, 0.25, 0.28],
    },
    {
        "name": "Pinnacle Healthcare Systems",
        "ticker": "PHCS",
        "sector": "Healthcare",
        "description": "Operates a network of specialty hospitals and outpatient clinics, with a growing telemedicine division providing remote diagnostics and patient monitoring.",
        "segments": ["Hospital Operations", "Outpatient Clinics", "Telemedicine"],
        "segment_shares": [0.55, 0.30, 0.15],
        "base_revenue": 1800,
        "growth_rate": 0.12,
        "gross_margin": 0.45,
        "opex_ratio": 0.25,
        "seasonality": [0.24, 0.25, 0.25, 0.26],
    },
    {
        "name": "Atlas Industrial Holdings",
        "ticker": "ATLH",
        "sector": "Industrials",
        "description": "A manufacturer of precision engineered components for aerospace, automotive, and heavy machinery industries with facilities in the US and Germany.",
        "segments": ["Aerospace Components", "Automotive Parts", "Heavy Machinery"],
        "segment_shares": [0.45, 0.35, 0.20],
        "base_revenue": 2800,
        "growth_rate": 0.04,
        "gross_margin": 0.38,
        "opex_ratio": 0.20,
        "seasonality": [0.24, 0.25, 0.26, 0.25],
    },
    {
        "name": "Silverline Financial Group",
        "ticker": "SLFG",
        "sector": "Financial Services",
        "description": "A mid-cap financial services firm offering wealth management, commercial lending, and insurance brokerage services to high-net-worth individuals and SMBs.",
        "segments": ["Wealth Management", "Commercial Lending", "Insurance"],
        "segment_shares": [0.40, 0.40, 0.20],
        "base_revenue": 950,
        "growth_rate": 0.10,
        "gross_margin": 0.72,
        "opex_ratio": 0.45,
        "seasonality": [0.24, 0.25, 0.25, 0.26],
    },
    {
        "name": "Greenfield Agricultural Inc.",
        "ticker": "GFAG",
        "sector": "Agriculture",
        "description": "Engages in large-scale crop production, agricultural technology development, and distribution of organic fertilizers and seed products.",
        "segments": ["Crop Production", "AgTech Solutions", "Fertilizers & Seeds"],
        "segment_shares": [0.50, 0.25, 0.25],
        "base_revenue": 1600,
        "growth_rate": 0.07,
        "gross_margin": 0.35,
        "opex_ratio": 0.18,
        "seasonality": [0.18, 0.30, 0.32, 0.20],
    },
    {
        "name": "Nexus Communications Corp.",
        "ticker": "NXCC",
        "sector": "Telecommunications",
        "description": "Provides wireless telecommunications services and broadband infrastructure to residential and enterprise customers across the Midwest and Southern US.",
        "segments": ["Wireless Services", "Broadband", "Enterprise Solutions"],
        "segment_shares": [0.50, 0.30, 0.20],
        "base_revenue": 4200,
        "growth_rate": 0.03,
        "gross_margin": 0.58,
        "opex_ratio": 0.32,
        "seasonality": [0.24, 0.25, 0.25, 0.26],
    },
    {
        "name": "Ironclad Defense Systems",
        "ticker": "ICDS",
        "sector": "Defense",
        "description": "Designs and manufactures advanced defense electronics, surveillance systems, and cybersecurity solutions for government and allied military agencies.",
        "segments": ["Defense Electronics", "Surveillance", "Cybersecurity"],
        "segment_shares": [0.45, 0.30, 0.25],
        "base_revenue": 2200,
        "growth_rate": 0.08,
        "gross_margin": 0.44,
        "opex_ratio": 0.24,
        "seasonality": [0.22, 0.25, 0.25, 0.28],
    },
    {
        "name": "Starboard Logistics Inc.",
        "ticker": "STLG",
        "sector": "Transportation",
        "description": "A full-service logistics and freight transportation company operating a fleet of 2,400 trucks and 15 distribution centers across North America.",
        "segments": ["Freight Transport", "Warehousing", "Last-Mile Delivery"],
        "segment_shares": [0.55, 0.25, 0.20],
        "base_revenue": 3100,
        "growth_rate": 0.06,
        "gross_margin": 0.30,
        "opex_ratio": 0.18,
        "seasonality": [0.23, 0.24, 0.25, 0.28],
    },
    {
        "name": "Cascade Pharmaceuticals",
        "ticker": "CSPH",
        "sector": "Pharmaceuticals",
        "description": "A specialty pharmaceutical company focused on developing and commercializing treatments for rare neurological disorders and autoimmune diseases.",
        "segments": ["Neurology", "Autoimmune", "Research Pipeline"],
        "segment_shares": [0.50, 0.35, 0.15],
        "base_revenue": 780,
        "growth_rate": 0.22,
        "gross_margin": 0.75,
        "opex_ratio": 0.48,
        "seasonality": [0.24, 0.25, 0.25, 0.26],
    },
    {
        "name": "Horizon Real Estate Trust",
        "ticker": "HRET",
        "sector": "Real Estate",
        "description": "A diversified REIT owning and managing Class A office buildings, mixed-use developments, and industrial warehouses in major US metropolitan areas.",
        "segments": ["Office Properties", "Mixed-Use", "Industrial"],
        "segment_shares": [0.45, 0.30, 0.25],
        "base_revenue": 620,
        "growth_rate": 0.09,
        "gross_margin": 0.62,
        "opex_ratio": 0.30,
        "seasonality": [0.24, 0.25, 0.25, 0.26],
    },
    {
        "name": "Redwood Retail Partners",
        "ticker": "RWRP",
        "sector": "Retail",
        "description": "Operates a chain of 340 premium home furnishing and lifestyle stores with a rapidly growing e-commerce platform representing 28% of total sales.",
        "segments": ["Brick & Mortar Stores", "E-Commerce", "Private Label"],
        "segment_shares": [0.52, 0.28, 0.20],
        "base_revenue": 1450,
        "growth_rate": 0.05,
        "gross_margin": 0.48,
        "opex_ratio": 0.32,
        "seasonality": [0.20, 0.22, 0.24, 0.34],
    },
    {
        "name": "Summit Mining Corporation",
        "ticker": "SMMC",
        "sector": "Mining",
        "description": "Engages in the exploration and production of copper, lithium, and rare earth minerals with operations in Nevada, Chile, and Western Australia.",
        "segments": ["Copper", "Lithium", "Rare Earth Minerals"],
        "segment_shares": [0.50, 0.30, 0.20],
        "base_revenue": 1900,
        "growth_rate": 0.11,
        "gross_margin": 0.40,
        "opex_ratio": 0.20,
        "seasonality": [0.24, 0.26, 0.26, 0.24],
    },
    {
        "name": "Bluewater Maritime Holdings",
        "ticker": "BWMH",
        "sector": "Shipping",
        "description": "An international shipping company operating a fleet of 85 vessels including bulk carriers, container ships, and LNG tankers across major global trade routes.",
        "segments": ["Bulk Carriers", "Container Ships", "LNG Tankers"],
        "segment_shares": [0.40, 0.35, 0.25],
        "base_revenue": 2600,
        "growth_rate": 0.04,
        "gross_margin": 0.33,
        "opex_ratio": 0.19,
        "seasonality": [0.24, 0.25, 0.26, 0.25],
    },
]

# Períodos: 3 anos de dados trimestrais (FY2021, FY2022, FY2023)
YEARS = [2021, 2022, 2023]
QUARTERS = ["Q1", "Q2", "Q3", "Q4"]


# ==========================================================================
# Estruturas de dados financeiros
# ==========================================================================

@dataclass
class QuarterlyIncome:
    """Demonstração de resultado trimestral."""
    year: int
    quarter: str
    revenue: float
    cost_of_revenue: float
    gross_profit: float
    rd_expense: float
    sga_expense: float
    operating_income: float
    interest_expense: float
    tax_expense: float
    net_income: float
    # Dados por segmento
    segment_revenue: Dict[str, float] = field(default_factory=dict)


@dataclass
class AnnualBalanceSheet:
    """Balanço patrimonial anual."""
    year: int
    cash: float
    accounts_receivable: float
    inventory: float
    other_current_assets: float
    total_current_assets: float
    ppe_net: float
    goodwill: float
    intangible_assets: float
    other_noncurrent_assets: float
    total_assets: float
    accounts_payable: float
    short_term_debt: float
    accrued_liabilities: float
    total_current_liabilities: float
    long_term_debt: float
    other_noncurrent_liabilities: float
    total_liabilities: float
    common_stock: float
    retained_earnings: float
    total_equity: float


@dataclass
class AnnualCashFlow:
    """Demonstração de fluxo de caixa anual."""
    year: int
    net_income: float
    depreciation: float
    stock_based_comp: float
    change_working_capital: float
    operating_cash_flow: float
    capex: float
    acquisitions: float
    investing_cash_flow: float
    debt_issued: float
    debt_repaid: float
    dividends_paid: float
    financing_cash_flow: float
    net_change_cash: float


@dataclass
class CompanyData:
    """Dados financeiros completos de uma empresa."""
    profile: dict
    quarterly_income: List[QuarterlyIncome]
    balance_sheets: List[AnnualBalanceSheet]
    cash_flows: List[AnnualCashFlow]


# ==========================================================================
# Geração de dados financeiros
# ==========================================================================

def _noise(base: float, pct: float = 0.03) -> float:
    """Adiciona ruído gaussiano a um valor base."""
    return base * (1 + random.gauss(0, pct))


def generate_company_data(profile: dict, rng: random.Random) -> CompanyData:
    """Gera dados financeiros completos para uma empresa."""

    base_rev = profile["base_revenue"]
    growth = profile["growth_rate"]
    gm = profile["gross_margin"]
    opex_r = profile["opex_ratio"]
    season = profile["seasonality"]
    segments = profile["segments"]
    seg_shares = profile["segment_shares"]

    quarterly_income: List[QuarterlyIncome] = []
    annual_net_income: Dict[int, float] = {}

    for yi, year in enumerate(YEARS):
        annual_rev = base_rev * ((1 + growth) ** yi)
        year_net = 0.0

        for qi, qtr in enumerate(QUARTERS):
            rev = _noise(annual_rev * season[qi], 0.02)
            cogs = _noise(rev * (1 - gm), 0.02)
            gross = rev - cogs

            # Despesas operacionais divididas entre P&D e SG&A
            total_opex = _noise(rev * opex_r, 0.03)
            rd = total_opex * rng.uniform(0.35, 0.50)
            sga = total_opex - rd

            op_income = gross - total_opex
            interest = _noise(base_rev * 0.005, 0.10)
            pretax = op_income - interest
            tax = max(pretax * rng.uniform(0.18, 0.25), 0) if pretax > 0 else 0
            ni = pretax - tax
            year_net += ni

            seg_rev = {}
            remaining = rev
            for si, seg in enumerate(segments[:-1]):
                sr = _noise(rev * seg_shares[si], 0.02)
                seg_rev[seg] = round(sr, 1)
                remaining -= sr
            seg_rev[segments[-1]] = round(remaining, 1)

            quarterly_income.append(QuarterlyIncome(
                year=year, quarter=qtr,
                revenue=round(rev, 1),
                cost_of_revenue=round(cogs, 1),
                gross_profit=round(gross, 1),
                rd_expense=round(rd, 1),
                sga_expense=round(sga, 1),
                operating_income=round(op_income, 1),
                interest_expense=round(interest, 1),
                tax_expense=round(tax, 1),
                net_income=round(ni, 1),
                segment_revenue=seg_rev,
            ))

        annual_net_income[year] = year_net

    # --- Balanço patrimonial anual ---
    balance_sheets: List[AnnualBalanceSheet] = []
    for yi, year in enumerate(YEARS):
        annual_rev = sum(q.revenue for q in quarterly_income if q.year == year)
        ni = annual_net_income[year]

        cash = _noise(annual_rev * rng.uniform(0.08, 0.15), 0.05)
        ar = _noise(annual_rev * rng.uniform(0.10, 0.18), 0.03)
        inv = _noise(annual_rev * rng.uniform(0.05, 0.12), 0.03)
        other_ca = _noise(annual_rev * 0.03, 0.05)
        tca = cash + ar + inv + other_ca

        ppe = _noise(annual_rev * rng.uniform(0.25, 0.50), 0.03)
        goodwill = _noise(annual_rev * rng.uniform(0.10, 0.25), 0.02)
        intang = _noise(annual_rev * rng.uniform(0.05, 0.12), 0.02)
        other_nca = _noise(annual_rev * 0.04, 0.05)
        ta = tca + ppe + goodwill + intang + other_nca

        ap = _noise(annual_rev * rng.uniform(0.06, 0.10), 0.03)
        std = _noise(annual_rev * rng.uniform(0.02, 0.06), 0.05)
        accrued = _noise(annual_rev * rng.uniform(0.04, 0.08), 0.03)
        tcl = ap + std + accrued

        ltd = _noise(annual_rev * rng.uniform(0.15, 0.35), 0.03)
        other_ncl = _noise(annual_rev * 0.05, 0.05)
        tl = tcl + ltd + other_ncl

        equity = ta - tl
        cs = _noise(equity * 0.30, 0.05)
        re = equity - cs

        balance_sheets.append(AnnualBalanceSheet(
            year=year,
            cash=round(cash, 1), accounts_receivable=round(ar, 1),
            inventory=round(inv, 1), other_current_assets=round(other_ca, 1),
            total_current_assets=round(tca, 1),
            ppe_net=round(ppe, 1), goodwill=round(goodwill, 1),
            intangible_assets=round(intang, 1),
            other_noncurrent_assets=round(other_nca, 1),
            total_assets=round(ta, 1),
            accounts_payable=round(ap, 1), short_term_debt=round(std, 1),
            accrued_liabilities=round(accrued, 1),
            total_current_liabilities=round(tcl, 1),
            long_term_debt=round(ltd, 1),
            other_noncurrent_liabilities=round(other_ncl, 1),
            total_liabilities=round(tl, 1),
            common_stock=round(cs, 1), retained_earnings=round(re, 1),
            total_equity=round(equity, 1),
        ))

    # --- Fluxo de caixa anual ---
    cash_flows: List[AnnualCashFlow] = []
    for yi, year in enumerate(YEARS):
        ni = annual_net_income[year]
        annual_rev = sum(q.revenue for q in quarterly_income if q.year == year)
        bs = balance_sheets[yi]

        depr = _noise(bs.ppe_net * rng.uniform(0.08, 0.15), 0.03)
        sbc = _noise(annual_rev * rng.uniform(0.01, 0.04), 0.05)
        wc_change = _noise(0, 0.20) * annual_rev * 0.02
        ocf = ni + depr + sbc + wc_change

        capex = -abs(_noise(annual_rev * rng.uniform(0.04, 0.10), 0.03))
        acq = -abs(_noise(annual_rev * rng.uniform(0, 0.05), 0.10)) if rng.random() > 0.5 else 0
        icf = capex + acq

        debt_iss = _noise(annual_rev * rng.uniform(0, 0.08), 0.10) if rng.random() > 0.6 else 0
        debt_rep = -abs(_noise(annual_rev * rng.uniform(0.02, 0.06), 0.05))
        divs = -abs(_noise(ni * rng.uniform(0.15, 0.35), 0.05)) if ni > 0 else 0
        fcf_val = ocf + capex + acq + debt_iss + debt_rep + divs

        cash_flows.append(AnnualCashFlow(
            year=year,
            net_income=round(ni, 1),
            depreciation=round(depr, 1),
            stock_based_comp=round(sbc, 1),
            change_working_capital=round(wc_change, 1),
            operating_cash_flow=round(ocf, 1),
            capex=round(capex, 1),
            acquisitions=round(acq, 1),
            investing_cash_flow=round(icf, 1),
            debt_issued=round(debt_iss, 1),
            debt_repaid=round(debt_rep, 1),
            dividends_paid=round(divs, 1),
            financing_cash_flow=round(debt_iss + debt_rep + divs, 1),
            net_change_cash=round(ocf + icf + debt_iss + debt_rep + divs, 1),
        ))

    return CompanyData(
        profile=profile,
        quarterly_income=quarterly_income,
        balance_sheets=balance_sheets,
        cash_flows=cash_flows,
    )


# ==========================================================================
# Renderização dos registros financeiros como texto
# ==========================================================================

def _fmt(val: float, prefix: str = "$") -> str:
    """Formata valor monetário."""
    if val < 0:
        return f"({prefix}{abs(val):,.1f})"
    return f"{prefix}{val:,.1f}"


def _pct(val: float) -> str:
    """Formata percentual."""
    sign = "+" if val >= 0 else ""
    return f"{sign}{val:.1f}%"


def render_company(company: CompanyData) -> str:
    """Renderiza os registros financeiros de uma empresa como texto formatado."""
    p = company.profile
    lines = []

    # --- Cabeçalho ---
    lines.append("=" * 80)
    lines.append(f"  {p['name'].upper()} ({p['ticker']})")
    lines.append(f"  Sector: {p['sector']}")
    lines.append(f"  Financial Records — FY{YEARS[0]}–FY{YEARS[-1]}")
    lines.append("=" * 80)
    lines.append("")
    lines.append("COMPANY OVERVIEW")
    lines.append("-" * 40)
    lines.append(p["description"])
    lines.append("")

    # --- Demonstração de resultado trimestral ---
    lines.append("CONSOLIDATED INCOME STATEMENT — QUARTERLY (USD millions)")
    lines.append("-" * 72)

    header = f"{'Period':<12}"
    for year in YEARS:
        for qtr in QUARTERS:
            header += f"{qtr} {year:>6}  "
    # Renderizar por ano para caber na tela
    for year in YEARS:
        lines.append(f"  Fiscal Year {year}")
        lines.append(f"  {'':.<28} {'Q1':>10} {'Q2':>10} {'Q3':>10} {'Q4':>10} {'FY Total':>10}")
        qs = [q for q in company.quarterly_income if q.year == year]
        fy_rev = sum(q.revenue for q in qs)
        fy_cogs = sum(q.cost_of_revenue for q in qs)
        fy_gross = sum(q.gross_profit for q in qs)
        fy_rd = sum(q.rd_expense for q in qs)
        fy_sga = sum(q.sga_expense for q in qs)
        fy_op = sum(q.operating_income for q in qs)
        fy_int = sum(q.interest_expense for q in qs)
        fy_tax = sum(q.tax_expense for q in qs)
        fy_ni = sum(q.net_income for q in qs)

        def _row(label, vals, total):
            cols = "".join(f"{_fmt(v):>10}" for v in vals)
            return f"  {label:<28} {cols} {_fmt(total):>10}"

        lines.append(_row("Revenue", [q.revenue for q in qs], fy_rev))
        lines.append(_row("Cost of Revenue", [q.cost_of_revenue for q in qs], fy_cogs))
        lines.append(_row("Gross Profit", [q.gross_profit for q in qs], fy_gross))
        lines.append(_row("R&D Expense", [q.rd_expense for q in qs], fy_rd))
        lines.append(_row("SG&A Expense", [q.sga_expense for q in qs], fy_sga))
        lines.append(_row("Operating Income", [q.operating_income for q in qs], fy_op))
        lines.append(_row("Interest Expense", [q.interest_expense for q in qs], fy_int))
        lines.append(_row("Income Tax", [q.tax_expense for q in qs], fy_tax))
        lines.append(_row("Net Income", [q.net_income for q in qs], fy_ni))
        lines.append("")

        # Gross margin percentual
        gm = (fy_gross / fy_rev * 100) if fy_rev else 0
        om = (fy_op / fy_rev * 100) if fy_rev else 0
        nm = (fy_ni / fy_rev * 100) if fy_rev else 0
        lines.append(f"  Margins — Gross: {gm:.1f}%  |  Operating: {om:.1f}%  |  Net: {nm:.1f}%")
        lines.append("")

    # --- Receita por segmento ---
    lines.append("REVENUE BY SEGMENT — QUARTERLY (USD millions)")
    lines.append("-" * 72)
    for year in YEARS:
        lines.append(f"  Fiscal Year {year}")
        qs = [q for q in company.quarterly_income if q.year == year]
        seg_names = list(qs[0].segment_revenue.keys())
        lines.append(f"  {'':.<28} {'Q1':>10} {'Q2':>10} {'Q3':>10} {'Q4':>10} {'FY Total':>10}")
        for seg in seg_names:
            vals = [q.segment_revenue[seg] for q in qs]
            total = sum(vals)
            cols = "".join(f"{_fmt(v):>10}" for v in vals)
            lines.append(f"  {seg:<28} {cols} {_fmt(total):>10}")
        fy_total = sum(q.revenue for q in qs)
        lines.append(f"  {'Total Revenue':<28} {'':>40} {_fmt(fy_total):>10}")
        lines.append("")

    # --- Balanço patrimonial ---
    lines.append("CONSOLIDATED BALANCE SHEET — ANNUAL (USD millions)")
    lines.append("-" * 60)
    hdr = f"  {'':.<36}" + "".join(f"{'FY' + str(bs.year):>10}" for bs in company.balance_sheets)
    lines.append(hdr)
    lines.append("  ASSETS")

    def _bs_row(label, attr):
        vals = "".join(f"{_fmt(getattr(bs, attr)):>10}" for bs in company.balance_sheets)
        return f"    {label:<34}{vals}"

    lines.append(_bs_row("Cash & Equivalents", "cash"))
    lines.append(_bs_row("Accounts Receivable", "accounts_receivable"))
    lines.append(_bs_row("Inventory", "inventory"))
    lines.append(_bs_row("Other Current Assets", "other_current_assets"))
    lines.append(_bs_row("Total Current Assets", "total_current_assets"))
    lines.append("")
    lines.append(_bs_row("PP&E (net)", "ppe_net"))
    lines.append(_bs_row("Goodwill", "goodwill"))
    lines.append(_bs_row("Intangible Assets", "intangible_assets"))
    lines.append(_bs_row("Other Non-Current Assets", "other_noncurrent_assets"))
    lines.append(_bs_row("TOTAL ASSETS", "total_assets"))
    lines.append("")
    lines.append("  LIABILITIES")
    lines.append(_bs_row("Accounts Payable", "accounts_payable"))
    lines.append(_bs_row("Short-Term Debt", "short_term_debt"))
    lines.append(_bs_row("Accrued Liabilities", "accrued_liabilities"))
    lines.append(_bs_row("Total Current Liabilities", "total_current_liabilities"))
    lines.append("")
    lines.append(_bs_row("Long-Term Debt", "long_term_debt"))
    lines.append(_bs_row("Other Non-Current Liabilities", "other_noncurrent_liabilities"))
    lines.append(_bs_row("TOTAL LIABILITIES", "total_liabilities"))
    lines.append("")
    lines.append("  SHAREHOLDERS' EQUITY")
    lines.append(_bs_row("Common Stock & APIC", "common_stock"))
    lines.append(_bs_row("Retained Earnings", "retained_earnings"))
    lines.append(_bs_row("TOTAL EQUITY", "total_equity"))
    lines.append("")

    # --- Fluxo de caixa ---
    lines.append("CONSOLIDATED CASH FLOW STATEMENT — ANNUAL (USD millions)")
    lines.append("-" * 60)
    hdr = f"  {'':.<36}" + "".join(f"{'FY' + str(cf.year):>10}" for cf in company.cash_flows)
    lines.append(hdr)

    def _cf_row(label, attr):
        vals = "".join(f"{_fmt(getattr(cf, attr)):>10}" for cf in company.cash_flows)
        return f"    {label:<34}{vals}"

    lines.append("  OPERATING ACTIVITIES")
    lines.append(_cf_row("Net Income", "net_income"))
    lines.append(_cf_row("Depreciation & Amortization", "depreciation"))
    lines.append(_cf_row("Stock-Based Compensation", "stock_based_comp"))
    lines.append(_cf_row("Changes in Working Capital", "change_working_capital"))
    lines.append(_cf_row("Operating Cash Flow", "operating_cash_flow"))
    lines.append("")
    lines.append("  INVESTING ACTIVITIES")
    lines.append(_cf_row("Capital Expenditures", "capex"))
    lines.append(_cf_row("Acquisitions", "acquisitions"))
    lines.append(_cf_row("Investing Cash Flow", "investing_cash_flow"))
    lines.append("")
    lines.append("  FINANCING ACTIVITIES")
    lines.append(_cf_row("Debt Issued", "debt_issued"))
    lines.append(_cf_row("Debt Repaid", "debt_repaid"))
    lines.append(_cf_row("Dividends Paid", "dividends_paid"))
    lines.append(_cf_row("Financing Cash Flow", "financing_cash_flow"))
    lines.append("")
    lines.append(_cf_row("Net Change in Cash", "net_change_cash"))
    lines.append("")

    # --- Métricas chave ---
    lines.append("KEY FINANCIAL METRICS")
    lines.append("-" * 60)
    lines.append(f"  {'Metric':.<36}" + "".join(f"{'FY' + str(y):>10}" for y in YEARS))
    for yi, year in enumerate(YEARS):
        pass  # Cabeçalho já feito

    fy_revs = []
    for year in YEARS:
        fy_revs.append(sum(q.revenue for q in company.quarterly_income if q.year == year))
    fy_ni_list = []
    for year in YEARS:
        fy_ni_list.append(sum(q.net_income for q in company.quarterly_income if q.year == year))

    # Revenue Growth
    rev_growths = ["N/A"]
    for i in range(1, len(fy_revs)):
        g = (fy_revs[i] - fy_revs[i-1]) / fy_revs[i-1] * 100
        rev_growths.append(f"{g:+.1f}%")
    lines.append(f"  {'Revenue Growth':.<36}" + "".join(f"{rg:>10}" for rg in rev_growths))

    # Gross Margin
    for year in YEARS:
        pass
    gms = []
    for year in YEARS:
        qs = [q for q in company.quarterly_income if q.year == year]
        rev = sum(q.revenue for q in qs)
        gp = sum(q.gross_profit for q in qs)
        gms.append(f"{gp/rev*100:.1f}%")
    lines.append(f"  {'Gross Margin':.<36}" + "".join(f"{g:>10}" for g in gms))

    # Operating Margin
    oms = []
    for year in YEARS:
        qs = [q for q in company.quarterly_income if q.year == year]
        rev = sum(q.revenue for q in qs)
        op = sum(q.operating_income for q in qs)
        oms.append(f"{op/rev*100:.1f}%")
    lines.append(f"  {'Operating Margin':.<36}" + "".join(f"{g:>10}" for g in oms))

    # Net Margin
    nms = []
    for i, year in enumerate(YEARS):
        nms.append(f"{fy_ni_list[i]/fy_revs[i]*100:.1f}%")
    lines.append(f"  {'Net Margin':.<36}" + "".join(f"{g:>10}" for g in nms))

    # Debt-to-Equity
    des = []
    for bs in company.balance_sheets:
        de = bs.total_liabilities / bs.total_equity if bs.total_equity != 0 else 0
        des.append(f"{de:.2f}x")
    lines.append(f"  {'Debt-to-Equity Ratio':.<36}" + "".join(f"{d:>10}" for d in des))

    # Current Ratio
    crs = []
    for bs in company.balance_sheets:
        cr = bs.total_current_assets / bs.total_current_liabilities if bs.total_current_liabilities != 0 else 0
        crs.append(f"{cr:.2f}x")
    lines.append(f"  {'Current Ratio':.<36}" + "".join(f"{c:>10}" for c in crs))

    # Free Cash Flow
    fcfs = []
    for cf in company.cash_flows:
        fcf = cf.operating_cash_flow + cf.capex
        fcfs.append(_fmt(round(fcf, 1)))
    lines.append(f"  {'Free Cash Flow':.<36}" + "".join(f"{f:>10}" for f in fcfs))

    # ROE
    roes = []
    for i, year in enumerate(YEARS):
        roe = fy_ni_list[i] / company.balance_sheets[i].total_equity * 100 if company.balance_sheets[i].total_equity != 0 else 0
        roes.append(f"{roe:.1f}%")
    lines.append(f"  {'Return on Equity (ROE)':.<36}" + "".join(f"{r:>10}" for r in roes))

    lines.append("")

    # --- Comparação trimestral YoY ---
    lines.append("QUARTERLY YEAR-OVER-YEAR COMPARISON")
    lines.append("-" * 72)
    for yi in range(1, len(YEARS)):
        y_prev, y_curr = YEARS[yi - 1], YEARS[yi]
        qs_prev = [q for q in company.quarterly_income if q.year == y_prev]
        qs_curr = [q for q in company.quarterly_income if q.year == y_curr]
        lines.append(f"  FY{y_prev} vs FY{y_curr}")
        lines.append(f"  {'Quarter':<12} {'Rev ' + str(y_prev):>12} {'Rev ' + str(y_curr):>12} {'Change':>10} {'GM ' + str(y_prev):>10} {'GM ' + str(y_curr):>10}")
        for qi in range(4):
            qp, qc = qs_prev[qi], qs_curr[qi]
            rev_chg = (qc.revenue - qp.revenue) / qp.revenue * 100
            gm_p = qp.gross_profit / qp.revenue * 100 if qp.revenue else 0
            gm_c = qc.gross_profit / qc.revenue * 100 if qc.revenue else 0
            lines.append(f"  {QUARTERS[qi]:<12} {_fmt(qp.revenue):>12} {_fmt(qc.revenue):>12} {_pct(rev_chg):>10} {gm_p:>9.1f}% {gm_c:>9.1f}%")
        # Totais anuais
        rev_p = sum(q.revenue for q in qs_prev)
        rev_c = sum(q.revenue for q in qs_curr)
        gp_p = sum(q.gross_profit for q in qs_prev)
        gp_c = sum(q.gross_profit for q in qs_curr)
        chg = (rev_c - rev_p) / rev_p * 100
        lines.append(f"  {'FY Total':<12} {_fmt(rev_p):>12} {_fmt(rev_c):>12} {_pct(chg):>10} {gp_p/rev_p*100:>9.1f}% {gp_c/rev_c*100:>9.1f}%")
        lines.append("")

    # --- Análise detalhada de segmentos ---
    lines.append("SEGMENT PERFORMANCE ANALYSIS")
    lines.append("-" * 72)
    seg_names = list(company.quarterly_income[0].segment_revenue.keys())
    for seg in seg_names:
        lines.append(f"  {seg}")
        for year in YEARS:
            qs = [q for q in company.quarterly_income if q.year == year]
            seg_vals = [q.segment_revenue[seg] for q in qs]
            seg_total = sum(seg_vals)
            total_rev = sum(q.revenue for q in qs)
            share = seg_total / total_rev * 100 if total_rev else 0
            lines.append(f"    FY{year}: Revenue ${seg_total:,.1f}M ({share:.1f}% of total)")
            lines.append(f"      Quarterly: " +
                         " | ".join(f"{QUARTERS[i]}: ${v:,.1f}M" for i, v in enumerate(seg_vals)))
        # YoY growth para o segmento
        if len(YEARS) >= 2:
            qs_prev = [q for q in company.quarterly_income if q.year == YEARS[-2]]
            qs_curr = [q for q in company.quarterly_income if q.year == YEARS[-1]]
            prev_total = sum(q.segment_revenue[seg] for q in qs_prev)
            curr_total = sum(q.segment_revenue[seg] for q in qs_curr)
            seg_growth = (curr_total - prev_total) / prev_total * 100 if prev_total else 0
            lines.append(f"    YoY Growth (FY{YEARS[-2]}-FY{YEARS[-1]}): {_pct(seg_growth)}")
        lines.append("")

    # --- Indicadores operacionais adicionais ---
    lines.append("ADDITIONAL OPERATING INDICATORS")
    lines.append("-" * 60)
    for year in YEARS:
        qs = [q for q in company.quarterly_income if q.year == year]
        rev = sum(q.revenue for q in qs)
        rd = sum(q.rd_expense for q in qs)
        sga = sum(q.sga_expense for q in qs)
        interest = sum(q.interest_expense for q in qs)
        bs_y = next(b for b in company.balance_sheets if b.year == year)
        cf_y = next(c for c in company.cash_flows if c.year == year)

        lines.append(f"  FY{year}")
        lines.append(f"    R&D as % of Revenue:           {rd/rev*100:.1f}%")
        lines.append(f"    SG&A as % of Revenue:          {sga/rev*100:.1f}%")
        lines.append(f"    Interest Coverage Ratio:        {sum(q.operating_income for q in qs)/interest:.1f}x" if interest > 0 else f"    Interest Coverage Ratio:        N/A")
        lines.append(f"    Asset Turnover:                 {rev/bs_y.total_assets:.2f}x")
        lines.append(f"    CapEx as % of Revenue:          {abs(cf_y.capex)/rev*100:.1f}%")
        if cf_y.dividends_paid != 0:
            ni = sum(q.net_income for q in qs)
            payout = abs(cf_y.dividends_paid) / ni * 100 if ni > 0 else 0
            lines.append(f"    Dividend Payout Ratio:          {payout:.1f}%")
        lines.append("")

    # --- Notas e disclaimers ---
    lines.append("NOTES TO FINANCIAL STATEMENTS")
    lines.append("-" * 40)
    lines.append(f"Note 1: Revenue is recognized in accordance with ASC 606.")
    lines.append(f"Note 2: Depreciation is computed using the straight-line method over")
    lines.append(f"  estimated useful lives of 3-15 years for property and equipment.")
    lines.append(f"Note 3: Goodwill of ${company.balance_sheets[-1].goodwill:,.1f} million represents")
    lines.append(f"  the excess of purchase price over fair value of acquired net assets.")
    lines.append(f"Note 4: Long-term debt of ${company.balance_sheets[-1].long_term_debt:,.1f} million")
    lines.append(f"  consists of senior unsecured notes bearing interest at variable rates.")
    lines.append(f"Note 5: The effective income tax rate for FY{YEARS[-1]} was")
    last_qs = [q for q in company.quarterly_income if q.year == YEARS[-1]]
    pretax_last = sum(q.net_income + q.tax_expense for q in last_qs)
    tax_last = sum(q.tax_expense for q in last_qs)
    eff_rate = tax_last / pretax_last * 100 if pretax_last > 0 else 0
    lines.append(f"  approximately {eff_rate:.1f}%, reflecting federal and state obligations.")
    lines.append("")

    # --- Notas da gestão ---
    lines.append("MANAGEMENT DISCUSSION & ANALYSIS")
    lines.append("-" * 40)

    rev_g = (fy_revs[-1] - fy_revs[-2]) / fy_revs[-2] * 100
    best_seg = max(company.quarterly_income[-1].segment_revenue, key=company.quarterly_income[-1].segment_revenue.get)
    ni_g = (fy_ni_list[-1] - fy_ni_list[-2]) / fy_ni_list[-2] * 100 if fy_ni_list[-2] != 0 else 0

    lines.append(f"Revenue for fiscal year {YEARS[-1]} reached ${fy_revs[-1]:,.1f} million,")
    lines.append(f"representing a {rev_g:+.1f}% change compared to the prior year.")
    lines.append(f"The {best_seg} segment continued to be the largest revenue contributor.")
    lines.append(f"Net income {'improved' if ni_g > 0 else 'declined'} by {abs(ni_g):.1f}% year-over-year,")
    lines.append(f"reflecting {'strong operational leverage' if ni_g > 0 else 'margin pressure from rising input costs'}.")
    lines.append("")
    lines.append(f"The company maintained a current ratio of {crs[-1]} and a")
    lines.append(f"debt-to-equity ratio of {des[-1]}, indicating {'healthy' if float(des[-1].replace('x','')) < 1.5 else 'elevated'} leverage levels.")

    ocf_last = company.cash_flows[-1].operating_cash_flow
    capex_last = abs(company.cash_flows[-1].capex)
    lines.append(f"Operating cash flow was ${ocf_last:,.1f} million, with capital expenditures")
    lines.append(f"of ${capex_last:,.1f} million directed toward {'capacity expansion and technology upgrades' if p['sector'] in ['Technology', 'Telecommunications'] else 'maintenance and growth initiatives'}.")
    lines.append("")
    fcf_last = company.cash_flows[-1].operating_cash_flow + company.cash_flows[-1].capex
    lines.append(f"Free cash flow for the year was ${fcf_last:,.1f} million, providing flexibility")
    lines.append(f"for strategic investments and shareholder return programs.")
    lines.append("")
    lines.append(f"Total headcount at year-end was approximately {int(fy_revs[-1] * random.uniform(2.5, 5.0)):,} employees")
    lines.append(f"across {random.choice(['12', '15', '18', '22', '8', '6'])} offices in {random.choice(['5', '7', '3', '9', '4', '11'])} countries.")
    lines.append("")
    lines.append(f"Looking ahead, management expects {'continued momentum driven by digital transformation initiatives' if p['growth_rate'] > 0.10 else 'stable performance with focus on operational efficiency and margin improvement'}.")
    lines.append(f"The board has approved a capital allocation plan of ${abs(company.cash_flows[-1].capex) * 1.1:,.1f} million")
    lines.append(f"for FY{YEARS[-1]+1}, with emphasis on {'R&D and product innovation' if p['sector'] in ['Technology', 'Pharmaceuticals', 'Healthcare'] else 'infrastructure modernization and capacity expansion'}.")
    lines.append("")
    lines.append("")

    return "\n".join(lines)


# ==========================================================================
# Geração de questões com gabarito
# ==========================================================================

@dataclass
class BenchmarkQuestion:
    """Uma questão do benchmark com contexto e gabarito."""
    id: str
    category: str
    difficulty: str
    company: str
    context: str
    question: str
    answer: str
    answer_numeric: Optional[float]
    tolerance: float
    reasoning: str


def _extract_income_context(company: CompanyData, year: int) -> str:
    """Extrai contexto da demonstração de resultado para um ano específico."""
    p = company.profile
    qs = [q for q in company.quarterly_income if q.year == year]
    lines = [
        f"Company: {p['name']} ({p['ticker']}) — {p['sector']}",
        f"Income Statement — FY{year} (USD millions)",
        f"{'':.<28} {'Q1':>10} {'Q2':>10} {'Q3':>10} {'Q4':>10} {'FY Total':>10}",
    ]
    fy = lambda attr: sum(getattr(q, attr) for q in qs)
    def row(label, attr):
        cols = "".join(f"{_fmt(getattr(q, attr)):>10}" for q in qs)
        return f"{label:<28} {cols} {_fmt(fy(attr)):>10}"
    lines.append(row("Revenue", "revenue"))
    lines.append(row("Cost of Revenue", "cost_of_revenue"))
    lines.append(row("Gross Profit", "gross_profit"))
    lines.append(row("R&D Expense", "rd_expense"))
    lines.append(row("SG&A Expense", "sga_expense"))
    lines.append(row("Operating Income", "operating_income"))
    lines.append(row("Interest Expense", "interest_expense"))
    lines.append(row("Income Tax", "tax_expense"))
    lines.append(row("Net Income", "net_income"))
    return "\n".join(lines)


def _extract_balance_context(company: CompanyData, year: int) -> str:
    """Extrai contexto do balanço patrimonial."""
    p = company.profile
    bs = next(b for b in company.balance_sheets if b.year == year)
    return (
        f"Company: {p['name']} ({p['ticker']}) — {p['sector']}\n"
        f"Balance Sheet — FY{year} (USD millions)\n"
        f"ASSETS\n"
        f"  Cash & Equivalents:          {_fmt(bs.cash)}\n"
        f"  Accounts Receivable:         {_fmt(bs.accounts_receivable)}\n"
        f"  Inventory:                   {_fmt(bs.inventory)}\n"
        f"  Other Current Assets:        {_fmt(bs.other_current_assets)}\n"
        f"  Total Current Assets:        {_fmt(bs.total_current_assets)}\n"
        f"  PP&E (net):                  {_fmt(bs.ppe_net)}\n"
        f"  Goodwill:                    {_fmt(bs.goodwill)}\n"
        f"  Intangible Assets:           {_fmt(bs.intangible_assets)}\n"
        f"  Other Non-Current Assets:    {_fmt(bs.other_noncurrent_assets)}\n"
        f"  TOTAL ASSETS:                {_fmt(bs.total_assets)}\n"
        f"\n"
        f"LIABILITIES\n"
        f"  Accounts Payable:            {_fmt(bs.accounts_payable)}\n"
        f"  Short-Term Debt:             {_fmt(bs.short_term_debt)}\n"
        f"  Accrued Liabilities:         {_fmt(bs.accrued_liabilities)}\n"
        f"  Total Current Liabilities:   {_fmt(bs.total_current_liabilities)}\n"
        f"  Long-Term Debt:              {_fmt(bs.long_term_debt)}\n"
        f"  Other Non-Current Liab.:     {_fmt(bs.other_noncurrent_liabilities)}\n"
        f"  TOTAL LIABILITIES:           {_fmt(bs.total_liabilities)}\n"
        f"\n"
        f"EQUITY\n"
        f"  Common Stock & APIC:         {_fmt(bs.common_stock)}\n"
        f"  Retained Earnings:           {_fmt(bs.retained_earnings)}\n"
        f"  TOTAL EQUITY:                {_fmt(bs.total_equity)}"
    )


def _extract_cashflow_context(company: CompanyData, year: int) -> str:
    """Extrai contexto do fluxo de caixa."""
    p = company.profile
    cf = next(c for c in company.cash_flows if c.year == year)
    return (
        f"Company: {p['name']} ({p['ticker']}) — {p['sector']}\n"
        f"Cash Flow Statement — FY{year} (USD millions)\n"
        f"OPERATING ACTIVITIES\n"
        f"  Net Income:                  {_fmt(cf.net_income)}\n"
        f"  Depreciation & Amort.:       {_fmt(cf.depreciation)}\n"
        f"  Stock-Based Compensation:    {_fmt(cf.stock_based_comp)}\n"
        f"  Changes in Working Capital:  {_fmt(cf.change_working_capital)}\n"
        f"  Operating Cash Flow:         {_fmt(cf.operating_cash_flow)}\n"
        f"\n"
        f"INVESTING ACTIVITIES\n"
        f"  Capital Expenditures:        {_fmt(cf.capex)}\n"
        f"  Acquisitions:                {_fmt(cf.acquisitions)}\n"
        f"  Investing Cash Flow:         {_fmt(cf.investing_cash_flow)}\n"
        f"\n"
        f"FINANCING ACTIVITIES\n"
        f"  Debt Issued:                 {_fmt(cf.debt_issued)}\n"
        f"  Debt Repaid:                 {_fmt(cf.debt_repaid)}\n"
        f"  Dividends Paid:              {_fmt(cf.dividends_paid)}\n"
        f"  Financing Cash Flow:         {_fmt(cf.financing_cash_flow)}\n"
        f"\n"
        f"Net Change in Cash:            {_fmt(cf.net_change_cash)}"
    )


def _extract_segment_context(company: CompanyData, year: int) -> str:
    """Extrai contexto de receita por segmento."""
    p = company.profile
    qs = [q for q in company.quarterly_income if q.year == year]
    seg_names = list(qs[0].segment_revenue.keys())
    lines = [
        f"Company: {p['name']} ({p['ticker']}) — {p['sector']}",
        f"Revenue by Segment — FY{year} (USD millions)",
        f"{'Segment':<28} {'Q1':>10} {'Q2':>10} {'Q3':>10} {'Q4':>10} {'FY Total':>10}",
    ]
    for seg in seg_names:
        vals = [q.segment_revenue[seg] for q in qs]
        total = sum(vals)
        cols = "".join(f"{_fmt(v):>10}" for v in vals)
        lines.append(f"{seg:<28} {cols} {_fmt(total):>10}")
    total_rev = sum(q.revenue for q in qs)
    lines.append(f"{'Total Revenue':<28} {'':>40} {_fmt(total_rev):>10}")
    return "\n".join(lines)


def _multi_year_income_context(company: CompanyData, years: List[int]) -> str:
    """Extrai contexto de demonstração de resultado para múltiplos anos."""
    parts = []
    for year in years:
        parts.append(_extract_income_context(company, year))
    return "\n\n".join(parts)


def generate_questions(companies: List[CompanyData], rng: random.Random) -> List[dict]:
    """Gera 200 questões de benchmark com gabaritos determinísticos."""
    questions: List[BenchmarkQuestion] = []
    qid = 0

    def add_q(cat, diff, comp, ctx, q_text, ans, ans_num, tol, reason):
        nonlocal qid
        qid += 1
        questions.append(BenchmarkQuestion(
            id=f"{cat}_{qid:03d}",
            category=cat,
            difficulty=diff,
            company=comp.profile["name"],
            context=ctx,
            question=q_text,
            answer=ans,
            answer_numeric=ans_num,
            tolerance=tol,
            reasoning=reason,
        ))

    for c in companies:
        # =====================================================================
        # CATEGORIA 1: Revenue Growth (crescimento de receita)
        # =====================================================================
        # Fácil: crescimento trimestral simples
        for year in YEARS:
            qs = [q for q in c.quarterly_income if q.year == year]
            if len(qs) >= 2:
                q1_rev = qs[0].revenue
                q2_rev = qs[1].revenue
                growth = (q2_rev - q1_rev) / q1_rev * 100
                ctx = _extract_income_context(c, year)
                add_q("revenue_growth", "easy", c, ctx,
                      f"What was the revenue growth rate from Q1 to Q2 in FY{year}?",
                      f"{growth:.1f}%", round(growth, 1), 0.5,
                      f"({q2_rev} - {q1_rev}) / {q1_rev} × 100 = {growth:.1f}%")

        # Médio: crescimento anual YoY
        for i in range(1, len(YEARS)):
            y1, y2 = YEARS[i-1], YEARS[i]
            rev1 = sum(q.revenue for q in c.quarterly_income if q.year == y1)
            rev2 = sum(q.revenue for q in c.quarterly_income if q.year == y2)
            growth = (rev2 - rev1) / rev1 * 100
            ctx = _multi_year_income_context(c, [y1, y2])
            add_q("revenue_growth", "medium", c, ctx,
                  f"What was the year-over-year revenue growth from FY{y1} to FY{y2}?",
                  f"{growth:.1f}%", round(growth, 1), 0.5,
                  f"FY{y1} Rev: ${rev1:.1f}M, FY{y2} Rev: ${rev2:.1f}M. Growth = ({rev2:.1f} - {rev1:.1f}) / {rev1:.1f} × 100 = {growth:.1f}%")

        # =====================================================================
        # CATEGORIA 2: Profitability (lucratividade)
        # =====================================================================
        for year in YEARS:
            qs = [q for q in c.quarterly_income if q.year == year]
            rev = sum(q.revenue for q in qs)
            gp = sum(q.gross_profit for q in qs)
            gm = gp / rev * 100
            ctx = _extract_income_context(c, year)
            add_q("profitability", "easy", c, ctx,
                  f"What was the gross margin for FY{year}?",
                  f"{gm:.1f}%", round(gm, 1), 0.5,
                  f"Gross Profit / Revenue = {gp:.1f} / {rev:.1f} × 100 = {gm:.1f}%")

        # Operating margin
        year = YEARS[-1]
        qs = [q for q in c.quarterly_income if q.year == year]
        rev = sum(q.revenue for q in qs)
        op = sum(q.operating_income for q in qs)
        om = op / rev * 100
        ctx = _extract_income_context(c, year)
        add_q("profitability", "medium", c, ctx,
              f"What was the operating margin for FY{year}?",
              f"{om:.1f}%", round(om, 1), 0.5,
              f"Operating Income / Revenue = {op:.1f} / {rev:.1f} × 100 = {om:.1f}%")

        # =====================================================================
        # CATEGORIA 3: Financial Ratios (índices financeiros)
        # =====================================================================
        year = YEARS[-1]
        bs = next(b for b in c.balance_sheets if b.year == year)
        cr = bs.total_current_assets / bs.total_current_liabilities
        ctx = _extract_balance_context(c, year)
        add_q("financial_ratios", "easy", c, ctx,
              f"What is the current ratio for FY{year}?",
              f"{cr:.2f}", round(cr, 2), 0.05,
              f"Total Current Assets / Total Current Liabilities = {bs.total_current_assets:.1f} / {bs.total_current_liabilities:.1f} = {cr:.2f}")

        # Debt-to-equity
        de = bs.total_liabilities / bs.total_equity
        add_q("financial_ratios", "easy", c, ctx,
              f"What is the debt-to-equity ratio for FY{year}?",
              f"{de:.2f}", round(de, 2), 0.05,
              f"Total Liabilities / Total Equity = {bs.total_liabilities:.1f} / {bs.total_equity:.1f} = {de:.2f}")

        # ROE
        ni = sum(q.net_income for q in c.quarterly_income if q.year == year)
        roe = ni / bs.total_equity * 100
        ctx_combined = _extract_income_context(c, year) + "\n\n" + _extract_balance_context(c, year)
        add_q("financial_ratios", "medium", c, ctx_combined,
              f"What is the Return on Equity (ROE) for FY{year}?",
              f"{roe:.1f}%", round(roe, 1), 1.0,
              f"Net Income / Total Equity = {ni:.1f} / {bs.total_equity:.1f} × 100 = {roe:.1f}%")

        # =====================================================================
        # CATEGORIA 4: Balance Sheet Analysis (análise patrimonial)
        # =====================================================================
        wc = bs.total_current_assets - bs.total_current_liabilities
        add_q("balance_sheet", "easy", c, _extract_balance_context(c, year),
              f"What is the working capital for FY{year}?",
              f"${wc:.1f} million", round(wc, 1), 1.0,
              f"Total Current Assets - Total Current Liabilities = {bs.total_current_assets:.1f} - {bs.total_current_liabilities:.1f} = {wc:.1f}")

        # =====================================================================
        # CATEGORIA 5: Cash Flow Analysis (análise de fluxo de caixa)
        # =====================================================================
        cf = next(cfx for cfx in c.cash_flows if cfx.year == year)
        fcf = cf.operating_cash_flow + cf.capex
        add_q("cash_flow", "medium", c, _extract_cashflow_context(c, year),
              f"What is the free cash flow for FY{year}?",
              f"${fcf:.1f} million", round(fcf, 1), 2.0,
              f"Operating Cash Flow + CapEx = {cf.operating_cash_flow:.1f} + ({cf.capex:.1f}) = {fcf:.1f}")

        # =====================================================================
        # CATEGORIA 6: Multi-step Reasoning (raciocínio multi-etapas)
        # =====================================================================
        # Projetar receita do próximo trimestre baseado no crescimento
        qs_last_yr = [q for q in c.quarterly_income if q.year == YEARS[-1]]
        qs_prev_yr = [q for q in c.quarterly_income if q.year == YEARS[-2]]
        if qs_last_yr and qs_prev_yr:
            q4_curr = qs_last_yr[3].revenue
            q4_prev = qs_prev_yr[3].revenue
            q4_growth = (q4_curr - q4_prev) / q4_prev
            projected = q4_curr * (1 + q4_growth)
            ctx = _multi_year_income_context(c, [YEARS[-2], YEARS[-1]])
            add_q("multi_step", "hard", c, ctx,
                  f"If Q4 revenue continues to grow at the same year-over-year rate observed between FY{YEARS[-2]} and FY{YEARS[-1]}, what would the projected Q4 FY{YEARS[-1]+1} revenue be?",
                  f"${projected:.1f} million", round(projected, 1), 3.0,
                  f"Q4 FY{YEARS[-2]}: ${q4_prev:.1f}M, Q4 FY{YEARS[-1]}: ${q4_curr:.1f}M. Growth = {q4_growth*100:.1f}%. Projected = {q4_curr:.1f} × (1 + {q4_growth:.4f}) = ${projected:.1f}M")

        # =====================================================================
        # CATEGORIA 7: Comparative Analysis (análise comparativa — segmentos)
        # =====================================================================
        year = YEARS[-1]
        qs = [q for q in c.quarterly_income if q.year == year]
        seg_totals = {}
        for seg in qs[0].segment_revenue:
            seg_totals[seg] = sum(q.segment_revenue[seg] for q in qs)
        best_seg = max(seg_totals, key=seg_totals.get)
        best_val = seg_totals[best_seg]
        ctx = _extract_segment_context(c, year)
        add_q("comparative", "easy", c, ctx,
              f"Which segment had the highest total revenue in FY{year}, and what was the amount?",
              f"{best_seg}: ${best_val:.1f} million", round(best_val, 1), 2.0,
              f"Segment revenues: {', '.join(f'{k}: ${v:.1f}M' for k,v in seg_totals.items())}. Highest: {best_seg} at ${best_val:.1f}M")

    # Embaralhar e limitar a 200 questões
    rng.shuffle(questions)
    questions = questions[:200]

    # Renumerar IDs
    for i, q in enumerate(questions):
        q.id = f"{q.category}_{i+1:03d}"

    return [asdict(q) for q in questions]


# ==========================================================================
# Ponto de entrada
# ==========================================================================

def main():
    """Gera o dataset completo: registros financeiros + questões de benchmark."""
    rng = random.Random(SEED)
    random.seed(SEED)

    print("Gerando dados financeiros para as empresas...")
    companies = [generate_company_data(p, rng) for p in COMPANY_PROFILES]

    # --- Renderizar registros financeiros ---
    print("Renderizando registros financeiros...")
    records_parts = []
    records_parts.append("=" * 80)
    records_parts.append("  FINANCIAL RECORDS ARCHIVE")
    records_parts.append("  Compiled Financial Statements & Analysis")
    records_parts.append(f"  Covering Fiscal Years {YEARS[0]}–{YEARS[-1]}")
    records_parts.append(f"  Report Date: December 31, {YEARS[-1]}")
    records_parts.append("=" * 80)
    records_parts.append("")
    records_parts.append("TABLE OF CONTENTS")
    records_parts.append("-" * 40)
    for i, c in enumerate(companies, 1):
        records_parts.append(f"  {i:2d}. {c.profile['name']} ({c.profile['ticker']}) — {c.profile['sector']}")
    records_parts.append("")
    records_parts.append("")

    header_text = "\n".join(records_parts)
    company_texts = [render_company(c) for c in companies]

    full_text = header_text + "\n".join(company_texts)
    line_count = full_text.count("\n") + 1

    print(f"  Total de linhas nos registros: {line_count}")

    # Salvar registros
    os.makedirs("data", exist_ok=True)
    records_path = os.path.join("data", "financial_records.txt")
    with open(records_path, "w", encoding="utf-8") as f:
        f.write(full_text)
    print(f"  Registros salvos em: {records_path}")

    # --- Gerar questões ---
    print("Gerando questões de benchmark...")
    questions = generate_questions(companies, rng)
    print(f"  Total de questões geradas: {len(questions)}")

    # Estatísticas das questões
    cats = {}
    diffs = {}
    for q in questions:
        cats[q["category"]] = cats.get(q["category"], 0) + 1
        diffs[q["difficulty"]] = diffs.get(q["difficulty"], 0) + 1
    print("  Distribuição por categoria:")
    for cat, count in sorted(cats.items()):
        print(f"    {cat}: {count}")
    print("  Distribuição por dificuldade:")
    for diff, count in sorted(diffs.items()):
        print(f"    {diff}: {count}")

    # Salvar questões
    benchmark_path = os.path.join("data", "benchmark.json")
    with open(benchmark_path, "w", encoding="utf-8") as f:
        json.dump(questions, f, indent=2, ensure_ascii=False)
    print(f"  Questões salvas em: {benchmark_path}")

    return full_text, questions


if __name__ == "__main__":
    main()
