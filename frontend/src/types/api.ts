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

export interface WorkOrder {
  id: number
  job_card_number: string
  customer_id: number
  vehicle_id: number
  advisor_id?: number | null
  status: string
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

export interface ApiError {
  code?: string
  message?: string
  details?: unknown
  detail?: unknown
}
