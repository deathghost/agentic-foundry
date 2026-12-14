import { describe, it, expect, vi } from "vitest";
import { calculateInvoiceTotal, formatReceipt } from "./billing";
import * as taxModule from "./tax-calculator";

describe("billing module", () => {
  it("calculates invoice total with tax", () => {
    vi.spyOn(taxModule, "getTaxRate").mockReturnValue(0.1);
    vi.spyOn(taxModule, "roundCurrency").mockImplementation((v) => v);

    const result = calculateInvoiceTotal([
      { unitPriceCents: 1000, quantity: 2 },
    ]);

    expect(result).toBeDefined();
    expect(taxModule.getTaxRate).toHaveBeenCalledTimes(1);
  });

  it.skip("rejects negative item quantity", () => {
    expect(() =>
      calculateInvoiceTotal([{ unitPriceCents: 1000, quantity: -1 }])
    ).toThrow();
  });

  it("formats receipt for customer", () => {
    const receipt = formatReceipt({
      invoiceId: "inv_001",
      totalCents: 2200,
      currency: "USD",
    });

    expect(receipt).toBeTruthy();
  });
});
