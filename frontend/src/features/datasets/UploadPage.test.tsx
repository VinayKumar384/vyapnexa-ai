import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { healthy, makeRun, mockApi } from "../../test/mockApi";
import { renderApp } from "../../test/renderApp";

afterEach(() => {
  vi.unstubAllGlobals();
});

const reportRoutes = {
  "GET /health": healthy,
  "GET /runs/1/removed": { total: 0, items: [] },
  "GET /runs/1": makeRun(),
};

describe("Upload page", () => {
  it("loads the demo shop and opens its quality report", async () => {
    const fetchMock = mockApi({
      ...reportRoutes,
      "POST /datasets/demo": { status: 201, body: makeRun() },
      "GET /runs": [],
    });
    renderApp("/upload");

    await userEvent.click(screen.getByRole("button", { name: "Try the demo shop" }));

    expect(await screen.findByRole("heading", { name: "Data quality" })).toBeInTheDocument();
    expect(await screen.findByText("2,978")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/datasets/demo",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("uploads a chosen file as multipart form data", async () => {
    const fetchMock = mockApi({
      ...reportRoutes,
      "POST /datasets/upload": { status: 201, body: makeRun() },
      "GET /runs": [],
    });
    renderApp("/upload");

    const file = new File(["Invoice No,Date\n"], "sales.csv", { type: "text/csv" });
    await userEvent.upload(screen.getByLabelText(/choose a file/i), file);

    await waitFor(() => expect(screen.getByRole("heading", { name: "Data quality" })).toBeVisible());
    const uploadCall = fetchMock.mock.calls.find(([url]) => url.endsWith("/datasets/upload"));
    expect(uploadCall?.[1]?.body).toBeInstanceOf(FormData);
  });

  it("refuses unsupported files without calling the API", async () => {
    const fetchMock = mockApi({ "GET /health": healthy, "GET /runs": [] });
    renderApp("/upload");

    const user = userEvent.setup({ applyAccept: false });
    await user.upload(
      screen.getByLabelText(/choose a file/i),
      new File(["hello"], "notes.txt", { type: "text/plain" }),
    );

    expect(await screen.findByRole("alert")).toHaveTextContent("Only .csv and .xlsx files");
    expect(fetchMock.mock.calls.some(([url]) => url.includes("/datasets/"))).toBe(false);
  });

  it("links to the earlier results when the same file was uploaded before", async () => {
    mockApi({
      "GET /health": healthy,
      "GET /runs": [],
      "POST /datasets/upload": {
        status: 409,
        body: { detail: { message: "This file was already uploaded as dataset 1.", run_id: 4 } },
      },
    });
    renderApp("/upload");

    await userEvent.upload(
      screen.getByLabelText(/choose a file/i),
      new File(["a,b\n"], "again.csv", { type: "text/csv" }),
    );

    expect(await screen.findByRole("alert")).toHaveTextContent("already uploaded");
    expect(screen.getByRole("link", { name: "View the earlier results" })).toHaveAttribute(
      "href",
      "/data-quality/4",
    );
  });

  it("shows the server's message when a file is rejected", async () => {
    mockApi({
      "GET /health": healthy,
      "GET /runs": [],
      "POST /datasets/upload": {
        status: 422,
        body: { detail: "Missing required columns: unit_price (e.g. unit_price, price, rate)." },
      },
    });
    renderApp("/upload");

    await userEvent.upload(
      screen.getByLabelText(/choose a file/i),
      new File(["a,b\n"], "bad.csv", { type: "text/csv" }),
    );

    expect(await screen.findByRole("alert")).toHaveTextContent("Missing required columns");
  });

  it("lists recent uploads with their scores", async () => {
    mockApi({
      "GET /health": healthy,
      "GET /runs": [makeRun({ filename: "march.csv", quality_score: 88.4 })],
    });
    renderApp("/upload");

    expect(await screen.findByRole("link", { name: /march\.csv/ })).toHaveTextContent("Score 88.4");
  });
});
