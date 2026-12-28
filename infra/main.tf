# Flex baseline adapted from Microsoft Azure Samples (see NOTICE).
locals {
  key = substr(sha256("${var.subscription_id}:${var.group}"), 0, 10)
  common = {
    group  = azurerm_resource_group.main.name
    region = azurerm_resource_group.main.location
    name   = "vellum${local.key}"
  }
  files = setunion(fileset("..", "*.py"), fileset("..", "static/**"),
    fileset("..", "templates/**"), fileset("..", "examples/**"),
  toset(["host.json", "requirements.txt", "collection.sql", "infra/release.py"]))
  revision = substr(sha256(join("", [for f in sort(tolist(local.files)) :
  filesha256("../${f}")])), 0, 12)
}
resource "azurerm_resource_group" "main" {
  name     = var.group
  location = var.region
}
module "data" {
  source = "./data"
  cfg    = local.common
}
module "reader" {
  source   = "./reader"
  cfg      = local.common
  clock    = var.clock
  store    = module.data.store
  endpoint = module.data.endpoint
  revision = local.revision
}
resource "azurerm_role_assignment" "storage" {
  for_each                         = toset(["Storage Blob Data Owner", "Storage Queue Data Contributor"])
  scope                            = module.data.store.id
  role_definition_name             = each.key
  principal_id                     = module.reader.principal
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
}
resource "azurerm_cosmosdb_sql_role_assignment" "records" {
  resource_group_name = local.common.group
  account_name        = local.common.name
  role_definition_id  = "${module.data.account}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002"
  principal_id        = module.reader.principal
  scope               = module.data.account
}
resource "terraform_data" "delivery" {
  triggers_replace = [local.revision, module.reader.principal]
  depends_on       = [module.data, azurerm_role_assignment.storage, azurerm_cosmosdb_sql_role_assignment.records]
  provisioner "local-exec" {
    command = "python release.py"
    environment = {
      TARGET_SUBSCRIPTION = var.subscription_id
      TARGET_GROUP        = local.common.group
      TARGET_APP          = module.reader.site
      TARGET_REVISION     = local.revision
    }
  }
}
output "url" {
  value = module.reader.url
}
output "revision" {
  value = local.revision
}
output "clock" {
  value = var.clock
}
