import { HRResumeScreenerServer } from "../src/mcpServer.js";

describe("HRResumeScreenerServer", () => {
    let serverInstance;

    beforeEach(() => {
        serverInstance = new HRResumeScreenerServer();
    });

    it("should initialize server", () => {
        expect(serverInstance.getServer()).toBeDefined();
    });
});
