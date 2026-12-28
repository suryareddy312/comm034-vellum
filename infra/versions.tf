terraform {
  required_version = ">= 1.9"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "= 4.81.0"
    }
  }
}
provider "azurerm" {
  features {}
  subscription_id                 = var.subscription_id
  storage_use_azuread             = true
  resource_provider_registrations = "none"
}
variable "subscription_id" {
  type = string
}
variable "region" {
  type    = string
  default = "germanywestcentral"
}
variable "group" {
  type    = string
  default = "rg-vellum-study"
}
variable "clock" {
  type    = string
  default = "0 0 */8 * * *"
  validation {
    condition     = contains(["0 0 */8 * * *", "0 */2 * * * *"], var.clock)
    error_message = "Use the standard interval or the two-minute trial."
  }
}
