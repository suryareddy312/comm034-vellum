variable "cfg" {
  type = object({ group = string, region = string, name = string })
}
variable "store" {
  type = object({ name = string, id = string, blobs = string, queue = string })
}
variable "clock" {
  type = string
}
variable "revision" {
  type = string
}
variable "endpoint" {
  type = string
}
resource "azurerm_service_plan" "flex" {
  name                = "${var.cfg.name}-flex"
  resource_group_name = var.cfg.group
  location            = var.cfg.region
  os_type             = "Linux"
  sku_name            = "FC1"
}
resource "azurerm_function_app_flex_consumption" "desk" {
  name                                           = var.cfg.name
  resource_group_name                            = var.cfg.group
  location                                       = var.cfg.region
  service_plan_id                                = azurerm_service_plan.flex.id
  storage_container_type                         = "blobContainer"
  storage_container_endpoint                     = "${var.store.blobs}deploymentpackage"
  storage_authentication_type                    = "SystemAssignedIdentity"
  runtime_name                                   = "python"
  runtime_version                                = "3.12"
  maximum_instance_count                         = 40
  instance_memory_in_mb                          = 2048
  http_concurrency                               = 6
  https_only                                     = true
  webdeploy_publish_basic_authentication_enabled = false
  identity {
    type = "SystemAssigned"
  }
  # AzureRM strips the empty legacy field on read. Guard the effective value.
  lifecycle {
    ignore_changes = [app_settings["AzureWebJobsStorage"]]
    postcondition {
      condition     = coalesce(lookup(self.app_settings, "AzureWebJobsStorage", ""), "blank") == "blank"
      error_message = "Host storage must rely on the configured managed identity."
    }
  }
  site_config {
    minimum_tls_version = "1.2"
  }
  app_settings = {
    # Prefer managed identity over the connection string injected by Flex.
    AzureWebJobsStorage              = ""
    AzureWebJobsStorage__accountName = var.store.name
    AzureWebJobsStorage__credential  = "managedidentity"
    Work__queueServiceUri            = var.store.queue
    Work__credential                 = "managedidentity"
    CATALOGUE_URL                    = var.endpoint
    BLOBS                            = var.store.blobs
    EDITION_CLOCK                    = var.clock
    REVISION                         = var.revision
  }
  tags = { "azd-service-name" = "api" }
}
output "site" {
  value = azurerm_function_app_flex_consumption.desk.name
}
output "principal" {
  value = azurerm_function_app_flex_consumption.desk.identity[0].principal_id
}
output "url" {
  value = "https://${azurerm_function_app_flex_consumption.desk.default_hostname}"
}
