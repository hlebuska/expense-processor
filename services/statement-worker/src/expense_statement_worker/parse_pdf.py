from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO

import pdfplumber

OUTPUT_CURRENCY = "KZT"


def normalize_header(value: str | None) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (value or "").casefold()).split())


def transaction_layout(row: list[str | None]) -> str | None:
    headers = [normalize_header(cell) for cell in row]
    if {"transaction date", "operation", "details", "amount"} <= set(headers):
        return "alatau"
    if {"date", "the amount", "currency", "operation", "details"} <= set(headers):
        return "freedom"
    if {"date", "amount", "transaction", "details"} <= set(headers):
        return "kaspi"
    return None


def parse_date_time(value: str | None) -> str | None:
    parts = [part.strip() for part in (value or "").splitlines() if part.strip()]
    if not parts:
        return None

    date_formats = ("%d.%m.%Y", "%d.%m.%y")
    parsed_date = None
    for date_format in date_formats:
        try:
            parsed_date = datetime.strptime(parts[0], date_format).date()
            break
        except ValueError:
            continue
    if parsed_date is None:
        return None

    if len(parts) > 1:
        try:
            parsed_time = datetime.strptime(parts[1], "%H:%M:%S").time()
            return datetime.combine(parsed_date, parsed_time).isoformat()
        except ValueError:
            pass
    return parsed_date.isoformat()


def parse_amount(value: str | None, decimal_separator: str) -> Decimal | None:
    cleaned = re.sub(r"[^0-9,.-]", "", value or "")
    if not cleaned:
        return None
    if decimal_separator == ",":
        cleaned = cleaned.replace(".", "").replace(",", ".")
    else:
        cleaned = cleaned.replace(",", "")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def header_indexes(layout: str, header: list[str | None]) -> dict[str, int]:
    names = [normalize_header(cell) for cell in header]
    indexes = {name: index for index, name in enumerate(names)}
    if layout == "alatau":
        return {
            "date": indexes["transaction date"],
            "operation": indexes["operation"],
            "details": indexes["details"],
            "income": indexes["income in account currency"],
            "expense": indexes["expense in account currency"],
        }
    if layout == "freedom":
        return {
            "date": indexes["date"],
            "amount": indexes["the amount"],
            "operation": indexes["operation"],
            "details": indexes["details"],
        }
    return {
        "date": indexes["date"],
        "amount": indexes["amount"],
        "operation": indexes["transaction"],
        "details": indexes["details"],
    }


def map_row(
    layout: str, indexes: dict[str, int], row: list[str | None]
) -> dict[str, str] | None:
    def cell(name: str) -> str:
        index = indexes[name]
        return (row[index] or "").strip() if index < len(row) else ""

    transaction_datetime = parse_date_time(cell("date"))
    operation_type = cell("operation")
    details = cell("details")

    if layout == "alatau":
        income = parse_amount(cell("income"), ".")
        expense = parse_amount(cell("expense"), ".")
        amount = (income or Decimal(0)) - (expense or Decimal(0))
        has_amount = income is not None or expense is not None
    else:
        amount = parse_amount(cell("amount"), "," if layout == "kaspi" else ".")
        has_amount = amount is not None

    if transaction_datetime is None or not operation_type or not has_amount:
        return None

    return {
        "transaction_datetime": transaction_datetime,
        "amount": str(amount),
        "currency": OUTPUT_CURRENCY,
        "operation_type": operation_type,
        "details": details,
    }


def parse_pdf(source: BytesIO) -> list[dict[str, str]]:
    records = []
    has_supported_table = False
    previous_layout = None
    previous_columns = None
    previous_indexes = None
    with pdfplumber.open(source) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables() or []
            last_layout = None
            last_columns = None
            for table_number, table in enumerate(tables, start=1):
                header_index = next(
                    (
                        index
                        for index, row in enumerate(table)
                        if transaction_layout(row)
                    ),
                    None,
                )
                if header_index is not None:
                    header = table[header_index]
                    layout = transaction_layout(header)
                    if layout is None:
                        continue
                    has_supported_table = True
                    indexes = header_indexes(layout, header)
                    start_index = header_index + 1
                    columns = len(header)
                elif (
                    table_number == 1
                    and previous_layout is not None
                    and previous_indexes is not None
                    and table
                    and len(table[0]) == previous_columns
                ):
                    layout = previous_layout
                    indexes = previous_indexes
                    start_index = 0
                    columns = previous_columns
                else:
                    last_layout = None
                    last_columns = None
                    continue

                for row in table[start_index:]:
                    if transaction_layout(row):
                        continue
                    record = map_row(layout, indexes, row)
                    if record is not None:
                        records.append(record)
                last_layout = layout
                last_columns = columns
                previous_indexes = indexes

            previous_layout = last_layout
            previous_columns = last_columns

    if not has_supported_table:
        raise ValueError("The PDF does not contain a supported bank statement table.")
    return records
