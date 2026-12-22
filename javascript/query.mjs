import { Workspace } from "./client.mjs";

const db = new Workspace(process.env.ADB_BASE_URL, process.env.ADB_API_KEY);
await db.bind();
const page = await db.execute("SELECT month, revenue FROM sales WHERE region = ? ORDER BY month", ["AMER"], 3);
console.log(page.rows);
