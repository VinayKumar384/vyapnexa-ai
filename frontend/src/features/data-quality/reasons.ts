export type ReasonInfo = { label: string; hint: string };

/** Plain-language names for the reason codes the pipeline stores. */
export const reasons: Record<string, ReasonInfo> = {
  duplicate: {
    label: "Duplicate row",
    hint: "An identical line already appeared earlier in the file. The first copy was kept.",
  },
  already_loaded: {
    label: "Already uploaded",
    hint: "This exact line was already loaded from an earlier file, so it was not counted twice.",
  },
  invalid_date: {
    label: "Invalid date",
    hint: "The date could not be read, for example 31/02/2026.",
  },
  missing_date: { label: "Missing date", hint: "The date cell was empty." },
  future_date: { label: "Date in the future", hint: "Sales cannot be dated after today." },
  missing_product: { label: "Missing product", hint: "The product name was empty." },
  missing_order_id: { label: "Missing invoice number", hint: "The invoice number was empty." },
  missing_quantity: { label: "Missing quantity", hint: "The quantity cell was empty." },
  invalid_quantity: { label: "Quantity is not a number", hint: "The quantity could not be read." },
  quantity_not_positive: {
    label: "Quantity is zero or negative",
    hint: "Sales lines need a quantity above zero.",
  },
  missing_unit_price: { label: "Missing price", hint: "The price cell was empty." },
  invalid_unit_price: { label: "Price is not a number", hint: "The price could not be read." },
  negative_price: { label: "Negative price", hint: "Prices cannot be below zero." },
};

export function reasonLabel(code: string): string {
  return reasons[code]?.label ?? code.replaceAll("_", " ");
}

export function reasonHint(code: string): string {
  return reasons[code]?.hint ?? "";
}
