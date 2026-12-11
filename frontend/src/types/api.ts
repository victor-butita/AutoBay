export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface UserMe {
  id: number
  email: string
  full_name: string
  phone?: string | null
  is_active: boolean
  is_staff: boolean
  roles: string[]
  permissions: string[]
}

export interface Customer {
  id: number
  first_name: string
  last_name: string
  full_name: string
  phone: string
  email?: string | null
  alternate_phone?: string | null
  id_number?: string | null
  address_line?: string | null
  city?: string | null
  notes?: string | null
  segment?: string | null
  is_active: boolean
  created_at: string
  updated_at: string
  vehicle_count: number
}

export interface CustomerListResponse {
  items: Customer[]
  total: number
  page: number
  page_size: number
}

export interface Vehicle {
  id: number
  customer_id: number
  registration_number: string
  make: string
  model: string
  year?: number | null
  colour?: string | null
  vin?: string | null
  engine_number?: string | null
  fuel_type?: string | null
  transmission?: string | null
  current_mileage?: number | null
  insurance_expiry?: string | null
  notes?: string | null
  is_active: boolean
  created_at: string
  updated_at: string
  customer_name?: string | null
}

export interface VehicleListResponse {
  items: Vehicle[]
  total: number
  page: number
  page_size: number
}

export interface StatusHistory {
  id: number
  from_status?: string | null
  to_status: string
  reason?: string | null
  created_at: string
}

export interface TrackingStage {
  code: string
  label: string
  description: string
  state: 'completed' | 'current' | 'upcoming' | 'skipped' | string
  reached_at?: string | null
}

export interface JobTracking {
  current_stage_code?: string | null
  current_stage_label?: string | null
  percent_complete: number
  is_cancelled: boolean
  is_on_hold: boolean
  summary: string
  stages: TrackingStage[]
}

export interface WorkOrder {
  id: number
  job_card_number: string
  customer_id: number
  vehicle_id: number
  advisor_id?: number | null
  status: string
  is_archived?: boolean
  priority: string
  service_category?: string | null
  reported_issue: string
  customer_description?: string | null
  customer_instructions?: string | null
  odometer_in?: number | null
  fuel_level?: string | null
  exterior_condition?: string | null
  damage_notes?: string | null
  belongings?: string | null
  received_at: string
  inspection_summary?: string | null
  diagnosis_notes?: string | null
  internal_notes?: string | null
  created_at: string
  updated_at: string
  customer_name?: string | null
  customer_phone?: string | null
  vehicle_registration?: string | null
  vehicle_label?: string | null
  advisor_name?: string | null
  status_history?: StatusHistory[]
  tracking?: JobTracking | null
}

export interface WorkOrderListResponse {
  items: WorkOrder[]
  total: number
  page: number
  page_size: number
}

export interface WorkshopBoardResponse {
  columns: Record<string, WorkOrder[]>
}

export interface QuotationItem {
  id: number
  line_type: string
  description: string
  quantity: string | number
  unit_price: string | number
  tax_rate: string | number
  line_total: string | number
  sort_order: number
  is_optional: boolean
}

export interface QuotationApproval {
  id: number
  decision: string
  channel: string
  comment?: string | null
  decided_by_user_id?: number | null
  created_at: string
}

export interface Quotation {
  id: number
  work_order_id: number
  quotation_number: string
  version: number
  status: string
  currency: string
  notes?: string | null
  customer_message?: string | null
  valid_until?: string | null
  subtotal: string | number
  tax_amount: string | number
  discount_amount: string | number
  total: string | number
  created_by_id?: number | null
  sent_at?: string | null
  decided_at?: string | null
  created_at: string
  updated_at: string
  job_card_number?: string | null
  customer_name?: string | null
  vehicle_registration?: string | null
  items: QuotationItem[]
  approvals: QuotationApproval[]
}

export interface AvailabilitySlot {
  id: number
  starts_at: string
  ends_at: string
  capacity: number
  booked_count: number
  remaining: number
  service_category?: string | null
  status: string
  label?: string | null
  notes?: string | null
  created_at: string
  is_bookable: boolean
}

export interface Appointment {
  id: number
  customer_id: number
  vehicle_id?: number | null
  availability_slot_id?: number | null
  scheduled_start: string
  scheduled_end?: string | null
  status: string
  service_category?: string | null
  notes?: string | null
  customer_notes?: string | null
  created_at: string
  updated_at: string
  customer_name?: string | null
  vehicle_registration?: string | null
  slot_label?: string | null
}

export interface PortalMe {
  user_id: number
  email: string
  full_name: string
  customer_id: number
  customer_name: string
  phone: string
}

export interface Supplier {
  id: number
  name: string
  contact_name?: string | null
  phone?: string | null
  email?: string | null
  city?: string | null
  notes?: string | null
  reliability_score?: number | null
  is_active: boolean
}

export interface Part {
  id: number
  sku: string
  name: string
  description?: string | null
  brand?: string | null
  category?: string | null
  item_kind?: 'PART' | 'TOOL' | 'MACHINERY' | string
  operational_status?: string | null
  unit: string
  buy_price: string | number
  sell_price: string | number
  qty_on_hand: string | number
  qty_reserved: string | number
  qty_available: string | number
  min_level: string | number
  preferred_supplier_id?: number | null
  preferred_supplier_name?: string | null
  is_active: boolean
  is_low_stock: boolean
}

export interface PartReservation {
  id: number
  part_id: number
  work_order_id: number
  quantity: string | number
  qty_issued: string | number
  qty_outstanding: string | number
  status: string
  notes?: string | null
  created_at: string
  part_sku?: string | null
  part_name?: string | null
  job_card_number?: string | null
}

export interface StockMovement {
  id: number
  part_id: number
  movement_type: string
  quantity: string | number
  unit_cost?: string | number | null
  reference_type?: string | null
  reference_id?: string | null
  notes?: string | null
  created_by_id?: number | null
  created_at: string
  part_sku?: string | null
  part_name?: string | null
}

export interface PurchaseOrderItem {
  id: number
  part_id: number
  description: string
  quantity_ordered: string | number
  quantity_received: string | number
  unit_cost: string | number
  line_total: string | number
  part_sku?: string | null
  part_name?: string | null
}

export interface PurchaseOrder {
  id: number
  po_number: string
  supplier_id: number
  status: string
  currency: string
  notes?: string | null
  ordered_at?: string | null
  expected_at?: string | null
  subtotal: string | number
  total: string | number
  created_at: string
  supplier_name?: string | null
  items: PurchaseOrderItem[]
}

export interface ApiError {
  code?: string
  message?: string
  details?: unknown
  detail?: unknown
}
