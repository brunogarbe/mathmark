---
title: "The Patient Investor's Laboratory"
subtitle: "Compounding, purchasing power, fees and risk through hypothetical scenarios"
lang: en
abstract: >
  Explore the arithmetic of investing without selecting a security or forecasting
  a market. Original scenarios reveal why growth, liquidity, diversification,
  fees and purchasing power answer different questions.
---

# Begin with the job of the money

A balance needed next month has a different job from capital intended for a
distant goal. Investor.gov relates asset allocation to time horizon and risk
tolerance, and explains diversification as spreading exposure [@allocation].
Read the [allocation guide](https://www.investor.gov/introduction-investing/getting-started/asset-allocation)
before interpreting any portfolio illustration.

This lesson is educational. All rates, balances, fees and paths below are
**hypothetical**, expressed in arbitrary currency units. They are neither
forecasts nor allocation recommendations.

| Instrument category | What the owner generally holds | Question to investigate |
| --- | --- | --- |
| Cash or a deposit | A monetary balance | Access terms, inflation and applicable protection |
| Bond | A debt claim | Credit quality, maturity and interest-rate sensitivity |
| Equity | An ownership interest | Business performance, valuation and price volatility |
| Pooled fund | A portfolio through a fund | Actual holdings, concentration, fees and structure |

A product label alone does not establish safety or diversification. Compare
holdings and contractual terms rather than counting account names.

# Compounding is a model, not a forecast

For an initial balance $P$ and constant annual return $r$, with no contributions,
withdrawals, fees or taxes:

$$
B_n=P(1+r)^n.
$$ {#eq-compound}

Investor.gov's [compound interest calculator](https://www.investor.gov/financial-tools-calculators/calculators/compound-interest-calculator)
provides a related scenario tool [@compound]. Our curves use three invented
constant rates simply to expose the arithmetic.

```plot {#fig-compound}
type: function
expressions:
  - {expression: "10000*1.03^x", label: "3 percent"}
  - {expression: "10000*1.05^x", label: "5 percent"}
  - {expression: "10000*1.07^x", label: "7 percent"}
domain: [0, 30]
xlabel: Years
ylabel: Nominal balance (currency units)
caption: Constant-rate illustrations from an initial 10000; no cash flows or taxes
```

The smoothness in [[#fig-compound]] is an assumption. Real investment returns
can vary and can be negative. A graph extending upward is not evidence of a
guaranteed payoff.

# Separate money from purchasing power

Assume, for another illustration, a 5% annual nominal return and 2% annual
inflation. The purchasing-power equivalent measured in today's units is:

$$
R_n=10000\left(\frac{1.05}{1.02}\right)^n.
$$ {#eq-real}

```plot {#fig-real}
type: function
expressions:
  - {expression: "10000*1.05^x", label: nominal}
  - {expression: "10000*(1.05/1.02)^x", label: "today's purchasing power"}
domain: [0, 30]
xlabel: Years
ylabel: Balance in stated units
caption: Identical nominal growth can represent less purchasing-power growth
```

The exact real annual rate in this model is $1.05/1.02-1$, not precisely
$5\%-2\%$. Subtracting rates is an approximation.

# Fees compound too

Investor.gov explains why fees reduce the capital left to grow [@fees];
see [Understanding Fees](https://www.investor.gov/introduction-investing/getting-started/understanding-fees).
Suppose a hypothetical portfolio earns 6% before an annual asset-based fee
charged after that year's return.

```plot {#fig-fees}
type: function
expressions:
  - {expression: "10000*(1.06*0.998)^x", label: "0.2 percent annual fee"}
  - {expression: "10000*(1.06*0.99)^x", label: "1.0 percent annual fee"}
domain: [0, 30]
xlabel: Years
ylabel: Nominal balance
caption: Same hypothetical gross return, different annual percentage fees
```

This simplified fee schedule omits trading charges, taxes and other costs.
An actual product may calculate or deduct fees differently.

# A deliberately rough road

The CSV below is an **invented six-year sequence**, generated locally. The risky
sleeve uses -20%, +15%, +8%, -10%, +18%, +6%; the defensive sleeve uses +3%,
+2%, -5%, +4%, +2.5%, +3%. The mixed portfolio starts each year with equal
weights, rebalances without costs, and earns the average of those year's rates.

```plot {#fig-paths}
type: line
file: data/portfolio-paths.csv
x: year
y: [risky, defensive, rebalanced_mix]
markers: true
xlabel: Scenario year
ylabel: Balance (currency units)
caption: Fabricated paths illustrate fluctuations, not historical performance
```

Diversification can reduce concentration, but it cannot guarantee a profit or
remove all losses. The mixed portfolio falls in year 1 even though the defensive
sleeve rises. Do not rank products from this constructed dataset.

**Exercises:** calculate the gain needed after a 20% loss to recover the starting
balance; the answer is 25%. Then introduce a withdrawal immediately after the
first loss. Explain why identical long-run average rates need not produce the
same outcome when cash flows occur at different times.

::: bibtex
@misc{allocation,
  author = {U.S. Securities and Exchange Commission},
  title = {Investor.gov: Asset Allocation and Diversification},
  year = {n.d.},
  url = {https://www.investor.gov/introduction-investing/getting-started/asset-allocation}
}
@misc{compound,
  author = {U.S. Securities and Exchange Commission},
  title = {Investor.gov: Compound Interest Calculator},
  year = {n.d.},
  url = {https://www.investor.gov/financial-tools-calculators/calculators/compound-interest-calculator}
}
@misc{fees,
  author = {U.S. Securities and Exchange Commission},
  title = {Investor.gov: Understanding Fees},
  year = {n.d.},
  url = {https://www.investor.gov/introduction-investing/getting-started/understanding-fees}
}
:::
