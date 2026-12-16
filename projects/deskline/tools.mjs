import {McpServer} from '@modelcontextprotocol/sdk/server/mcp.js'
import {StdioServerTransport} from '@modelcontextprotocol/sdk/server/stdio.js'
import {z} from 'zod'
import pg from 'pg'
import {PGlite} from '@electric-sql/pglite'

// Only this process owns a database connection. All data is synthetic.
const db = process.env.DATABASE_URL
  ? new pg.Pool({connectionString:process.env.DATABASE_URL})
  : new PGlite()
await db.query('CREATE TABLE IF NOT EXISTS desk_demo (id text PRIMARY KEY, days int, device text)')
await db.query("INSERT INTO desk_demo VALUES ('E102',8,'ThinkPad T14'),('E103',4,'MacBook Air') ON CONFLICT DO NOTHING")
await db.query('CREATE TABLE IF NOT EXISTS desk_tickets (id serial PRIMARY KEY, category text, created_at timestamptz DEFAULT now())')
const server = new McpServer({name:'desk-tools',version:'1.0.0'})
const reply = obj => ({content:[{type:'text',text:JSON.stringify(obj)}]})
server.tool('employee_record','Lookup the signed-in demo employee only',{
  employee:z.literal('E102'), field:z.enum(['days','device'])
},async ({employee,field})=>{
  const {rows}=await db.query('SELECT days, device FROM desk_demo WHERE id=$1',[employee])
  return reply({value:rows[0]?.[field] ?? null})
})
server.tool('create_ticket','Create a mock support ticket without retaining free text',{
  category:z.enum(['VPN','Password','Laptop','MFA','Payroll'])
},async ({category})=>{
  const {rows}=await db.query('INSERT INTO desk_tickets(category) VALUES ($1) RETURNING id',[category])
  return reply({id:rows[0].id})
})
await server.connect(new StdioServerTransport())
