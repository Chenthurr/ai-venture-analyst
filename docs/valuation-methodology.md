# Valuation methodology and assumptions

This application provides decision-support estimates, not investment advice or a fairness opinion. The inputs are user-supplied and outputs are sensitive to assumptions; review the method details before relying on a result.

## DCF

The discounted cash flow method estimates enterprise value from projected unlevered free cash flow:

`UFCF = EBIT - cash taxes + D&A - CapEx - change in NWC`

The current implementation makes these explicit assumptions:

- Revenue grows at the supplied annual growth rate.
- Gross margin is held constant at the current snapshot's gross margin.
- Operating expenses grow at half the projected revenue growth rate.
- Operating expenses should include D&A when D&A is recorded in the operating statement; D&A is then added back to calculate EBITDA and UFCF.
- Cash taxes are approximated as positive EBIT multiplied by the supplied tax rate. Net operating loss carryforwards and interest expense are not modeled.
- Annual D&A, CapEx and change in net working capital scale with projected revenue. A positive change in NWC consumes cash.
- The terminal growth rate is 3%. A Gordon Growth terminal value is omitted if the discount rate exceeds terminal growth by less than two percentage points.
- The result is enterprise value. The application does not convert it to equity value because debt and excess cash are not collected.

These assumptions are simplifications. They should be replaced with company-specific forecasts before using the estimate in a financing or investment decision.

## Blended valuation

The current blended estimate is an equal-weight arithmetic mean of the applicable methods. The displayed low-to-high range is the spread across included methods, not a statistical confidence interval. Berkus is displayed for context but excluded from the blend when revenue exists.

## Berkus

The Berkus output is an AI score-based adaptation that maps qualitative category scores linearly to dollar amounts. It is not a classical milestone-by-milestone evidence assessment.
