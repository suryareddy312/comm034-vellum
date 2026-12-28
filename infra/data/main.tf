variable "cfg" {
  type = object({ group = string, region = string, name = string })
}
resource "azurerm_storage_account" "assets" {
  name                            = var.cfg.name
  location                        = var.cfg.region
  resource_group_name             = var.cfg.group
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
  default_to_oauth_authentication = true
  min_tls_version                 = "TLS1_2"
}
resource "azurerm_storage_container" "area" {
  for_each              = toset(["inbox", "deploymentpackage", "editions"])
  name                  = each.key
  storage_account_id    = azurerm_storage_account.assets.id
  container_access_type = "private"
}
resource "azurerm_storage_queue" "work" {
  name               = "labels"
  storage_account_id = azurerm_storage_account.assets.id
}
resource "azurerm_storage_management_policy" "expiry" {
  storage_account_id = azurerm_storage_account.assets.id
  rule {
    name    = "expire-orphaned-inputs"
    enabled = true
    filters {
      prefix_match = ["inbox/"]
      blob_types   = ["blockBlob"]
    }
    actions {
      base_blob {
        delete_after_days_since_modification_greater_than = 1
      }
    }
  }
}
resource "azurerm_cosmosdb_account" "index" {
  name                         = var.cfg.name
  location                     = var.cfg.region
  resource_group_name          = var.cfg.group
  offer_type                   = "Standard"
  kind                         = "GlobalDocumentDB"
  local_authentication_enabled = false
  capabilities {
    name = "EnableServerless"
  }
  consistency_policy {
    consistency_level = "Session"
  }
  geo_location {
    location          = var.cfg.region
    failover_priority = 0
  }
}
resource "azurerm_cosmosdb_sql_database" "library" {
  name                = "vellum"
  resource_group_name = var.cfg.group
  account_name        = azurerm_cosmosdb_account.index.name
}
resource "azurerm_cosmosdb_sql_container" "labels" {
  name                  = "labels"
  resource_group_name   = var.cfg.group
  account_name          = azurerm_cosmosdb_account.index.name
  database_name         = azurerm_cosmosdb_sql_database.library.name
  partition_key_paths   = ["/id"]
  partition_key_version = 2
  default_ttl           = -1
  indexing_policy {
    indexing_mode = "consistent"
    included_path {
      path = "/state/?"
    }
    excluded_path {
      path = "/*"
    }
  }
}
output "store" {
  value = {
    name  = azurerm_storage_account.assets.name
    id    = azurerm_storage_account.assets.id
    blobs = azurerm_storage_account.assets.primary_blob_endpoint
    queue = azurerm_storage_account.assets.primary_queue_endpoint
  }
}
output "endpoint" {
  value = azurerm_cosmosdb_account.index.endpoint
}
output "account" {
  value = azurerm_cosmosdb_account.index.id
}
