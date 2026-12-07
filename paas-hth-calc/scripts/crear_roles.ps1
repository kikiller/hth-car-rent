# Crea el perfil de instancia que usan las EC2 de Elastic Beanstalk.
# Mínimo privilegio: solo la política administrada AWSElasticBeanstalkWebTier
# (subir registros a S3/CloudWatch y reportar estado). Sin acceso a otros servicios.
# Uso (desde paas-hth-calc):  powershell -ExecutionPolicy Bypass -File .\scripts\crear_roles.ps1
param([string]$Perfil = "AndyZepol")

$rol = "aws-elasticbeanstalk-ec2-role"
$confianza = Join-Path (Split-Path $PSScriptRoot -Parent) "infra\ec2-trust-policy.json"

aws iam get-role --role-name $rol --profile $Perfil *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Creando rol $rol..."
    aws iam create-role --role-name $rol --assume-role-policy-document "file://$confianza" --profile $Perfil --query "Role.Arn" --output text
} else { Write-Host "El rol $rol ya existe." }

aws iam attach-role-policy --role-name $rol --policy-arn "arn:aws:iam::aws:policy/AWSElasticBeanstalkWebTier" --profile $Perfil

aws iam get-instance-profile --instance-profile-name $rol --profile $Perfil *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Creando perfil de instancia $rol..."
    aws iam create-instance-profile --instance-profile-name $rol --profile $Perfil --query "InstanceProfile.Arn" --output text
    aws iam add-role-to-instance-profile --instance-profile-name $rol --role-name $rol --profile $Perfil
} else { Write-Host "El perfil de instancia $rol ya existe." }

Write-Host ""
Write-Host "Políticas del rol:"
aws iam list-attached-role-policies --role-name $rol --profile $Perfil --query "AttachedPolicies[].PolicyName" --output text
Write-Host "Perfil de instancia y su rol:"
aws iam get-instance-profile --instance-profile-name $rol --profile $Perfil --query "InstanceProfile.[InstanceProfileName, Roles[0].RoleName]" --output text
