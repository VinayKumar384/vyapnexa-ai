import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { AssistantAnswer } from "../../services/api";
import { healthy, mockApi } from "../../test/mockApi";
import { renderApp } from "../../test/renderApp";

afterEach(() => {
  vi.unstubAllGlobals();
});

const answer: AssistantAnswer = {
  answer: "Revenue was ₹570 from 3 orders.",
  verified: true,
  unverified_numbers: [],
  used_data: true,
  live_model: false,
  provider: "demo",
  steps: [{ tool: "get_kpis", args: {}, result: { revenue: 570, orders: 3 } }],
};

async function ask(question: string) {
  await userEvent.type(screen.getByLabelText("Your question"), question);
  await userEvent.click(screen.getByRole("button", { name: "Ask" }));
}

describe("AI assistant", () => {
  it("shows the answer, the number check and the tool trail", async () => {
    const fetchMock = mockApi({ "GET /health": healthy, "POST /assistant/ask": answer });
    renderApp("/assistant");

    await ask("What is my revenue?");

    expect(await screen.findByText("Revenue was ₹570 from 3 orders.")).toBeInTheDocument();
    expect(screen.getByText(/Every number in this answer was found in your data/)).toBeInTheDocument();
    expect(screen.getByText("Demo mode: scripted answers")).toBeInTheDocument();
    const call = fetchMock.mock.calls.find(([url]) => String(url).endsWith("/assistant/ask"));
    expect(JSON.parse(String(call?.[1]?.body))).toEqual({ question: "What is my revenue?" });

    const work = screen.getByText("Show your work").closest("details") as HTMLElement;
    expect(within(work).getByText(/Revenue, orders and averages/)).toBeInTheDocument();
    expect(within(work).getByText(/"revenue": 570/)).toBeInTheDocument();
  });

  it("warns loudly when a number could not be traced", async () => {
    mockApi({
      "GET /health": healthy,
      "POST /assistant/ask": { ...answer, verified: false, unverified_numbers: ["9,999"] },
    });
    renderApp("/assistant");

    await ask("Revenue?");

    expect(await screen.findByRole("alert")).toHaveTextContent(/Do not rely on these numbers: 9,999/);
    expect(screen.queryByText(/Every number in this answer was found/)).not.toBeInTheDocument();
  });

  it("runs a suggestion with one click", async () => {
    mockApi({ "GET /health": healthy, "POST /assistant/ask": answer });
    renderApp("/assistant");

    await userEvent.click(screen.getByRole("button", { name: "What were my top 5 products?" }));

    expect(await screen.findByText("Revenue was ₹570 from 3 orders.")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Try asking" })).not.toBeInTheDocument();
  });

  it("shows the server's message when the AI service fails", async () => {
    mockApi({
      "GET /health": healthy,
      "POST /assistant/ask": {
        status: 503,
        body: { detail: "The free AI quota is used up for now. Wait a minute and try again." },
      },
    });
    renderApp("/assistant");

    await ask("Revenue?");

    expect(await screen.findByRole("alert")).toHaveTextContent(/quota is used up/);
  });

  it("does not send an empty question", async () => {
    mockApi({ "GET /health": healthy });
    renderApp("/assistant");

    expect(screen.getByRole("button", { name: "Ask" })).toBeDisabled();
  });
});
