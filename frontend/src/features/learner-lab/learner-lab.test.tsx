import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { StudyTrackingCard } from "./study-tracking-card";
import { WhyStuck } from "./why-stuck";

vi.mock("@/hooks/use-toast", () => ({ useToast: () => ({ toast: vi.fn() }) }));

const api = vi.hoisted(() => ({
  settings: vi.fn(),
  setTracking: vi.fn(),
  profile: vi.fn(),
  deleteAll: vi.fn(),
  diagnosis: vi.fn(),
}));
vi.mock("@/lib/api/learner-lab", () => ({ learnerLabApi: api }));

const off = { available: false, tracking_enabled: false, decided: false, event_count: 0 };
const on = { available: true, tracking_enabled: false, decided: false, event_count: 0 };

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockReset());
});

describe("StudyTrackingCard", () => {
  it("renders nothing while the feature is off on the server", async () => {
    api.settings.mockResolvedValue(off);
    const { container } = render(<StudyTrackingCard />);
    await waitFor(() => expect(api.settings).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  it("starts unchecked and turns tracking on only when the learner ticks it", async () => {
    api.settings.mockResolvedValue(on);
    api.setTracking.mockResolvedValue({ ...on, tracking_enabled: true, decided: true });
    render(<StudyTrackingCard />);
    const box = await screen.findByRole("checkbox", { name: /learn from how i study/i });
    expect(box).not.toBeChecked();
    fireEvent.click(box);
    await waitFor(() => expect(api.setTracking).toHaveBeenCalledWith(true));
    await waitFor(() => expect(box).toBeChecked());
  });

  it("disables deleting when nothing is recorded", async () => {
    api.settings.mockResolvedValue(on);
    render(<StudyTrackingCard />);
    expect(await screen.findByRole("button", { name: /delete my study history/i })).toBeDisabled();
  });
});

describe("WhyStuck", () => {
  it("is hidden when the feature is off", async () => {
    api.settings.mockResolvedValue(off);
    const { container } = render(<WhyStuck subjectId="s" nodeId="n" />);
    await waitFor(() => expect(api.settings).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  it("lists suspects with their path and the not-a-verdict note", async () => {
    api.settings.mockResolvedValue(on);
    api.diagnosis.mockResolvedValue({
      concept_id: "n",
      name: "Percent",
      note: "These are possible starting points.",
      suspects: [
        {
          concept_id: "f",
          name: "Fractions",
          suspicion: 0.6,
          path: ["Fractions", "Percent"],
          reason: "mastery 0.20",
        },
      ],
    });
    render(<WhyStuck subjectId="s" nodeId="n" />);
    fireEvent.click(await screen.findByRole("button", { name: /why might i be stuck/i }));
    expect(await screen.findByText("Fractions")).toBeInTheDocument();
    expect(screen.getByText(/Fractions → Percent/)).toBeInTheDocument();
    expect(screen.getByText(/possible starting points/)).toBeInTheDocument();
  });
});
