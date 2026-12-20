"""
Ek arac (add-on car) dlc.rpf icerigini hazirlar: meta dosyalari + yft/ytd.
Cikti klasoru: pack/dlc  (Xml2Bin pack ile dlc.rpf yapilir)
"""
import os
import shutil
import glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NAME = "ceyocar"
DEV = "dlc_" + NAME
PACK = os.path.join(ROOT, "pack", "dlc")
OUT = os.path.join(ROOT, "out")

shutil.rmtree(os.path.join(ROOT, "pack"), ignore_errors=True)
data_dir = os.path.join(PACK, "common", "data")
veh_dir = os.path.join(PACK, "x64", "levels", "gta5", "vehicles.rpf")
os.makedirs(data_dir)
os.makedirs(veh_dir)


def w(path, text):
    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)


# ---------------------------------------------------------------- modeller
n = 0
for ext in ("yft", "ytd"):
    for f in glob.glob(os.path.join(OUT, f"*.{ext}")):
        shutil.copy(f, os.path.join(veh_dir, os.path.basename(f)))
        n += 1
print("modele ait dosya sayisi:", n)

# ---------------------------------------------------------------- content.xml
files = [
    ("common/data/handling.meta", "HANDLING_FILE"),
    ("common/data/vehicles.meta", "VEHICLE_METADATA_FILE"),
    ("common/data/carvariations.meta", "VEHICLE_VARIATION_FILE"),
]
items = ""
for path, typ in files:
    items += f"""    <Item>
      <filename>{DEV}:/{path}</filename>
      <fileType>{typ}</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
"""
items += f"""    <Item>
      <filename>{DEV}:/%PLATFORM%/levels/gta5/vehicles.rpf</filename>
      <fileType>RPF_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
"""
enable = "".join(f"        <Item>{DEV}:/{p}</Item>\n" for p, _ in files)
enable += f"        <Item>{DEV}:/%PLATFORM%/levels/gta5/vehicles.rpf</Item>\n"

w(os.path.join(PACK, "content.xml"), f"""<?xml version="1.0" encoding="UTF-8"?>
<CDataFileMgr__ContentsOfDataFileXml>
  <disabledFiles />
  <includedXmlFiles />
  <includedDataFiles />
  <dataFiles>
{items}  </dataFiles>
  <contentChangeSets>
    <Item>
      <changeSetName>{NAME.upper()}_AUTOGEN</changeSetName>
      <filesToInvalidate />
      <filesToDisable />
      <filesToEnable>
{enable}      </filesToEnable>
      <txdToLoad />
      <txdToUnload />
      <residentTxd />
      <residentAnims />
    </Item>
  </contentChangeSets>
  <patchFiles />
</CDataFileMgr__ContentsOfDataFileXml>
""")

w(os.path.join(PACK, "setup2.xml"), f"""<?xml version="1.0" encoding="UTF-8"?>
<SSetupData>
  <deviceName>{DEV}</deviceName>
  <datFile>content.xml</datFile>
  <timeStamp>01/01/2024 00:00:00</timeStamp>
  <nameHash>{NAME}</nameHash>
  <contentChangeSets />
  <contentChangeSetGroups>
    <Item>
      <NameHash>GROUP_STARTUP</NameHash>
      <ContentChangeSets>
        <Item>{NAME.upper()}_AUTOGEN</Item>
      </ContentChangeSets>
    </Item>
  </contentChangeSetGroups>
  <startupScript />
  <scriptCallstackSize value="0" />
  <type>EXTRACONTENT_COMPAT_PACK</type>
  <order value="1000" />
  <minorOrder value="0" />
  <isLevelPack value="false" />
  <dependencyPackHash />
  <requiredVersion />
</SSetupData>
""")

# ---------------------------------------------------------------- handling.meta
w(os.path.join(data_dir, "handling.meta"), f"""<?xml version="1.0" encoding="UTF-8"?>
<CHandlingDataMgr>
  <HandlingData>
    <Item type="CHandlingData">
      <handlingName>{NAME.upper()}</handlingName>
      <fMass value="1450.000000" />
      <fInitialDragCoeff value="8.000000" />
      <fPercentSubmerged value="85.000000" />
      <vecCentreOfMassOffset x="0.000000" y="0.000000" z="-0.150000" />
      <vecInertiaMultiplier x="1.000000" y="1.000000" z="1.000000" />
      <fDriveBiasFront value="0.000000" />
      <nInitialDriveGears value="6" />
      <fInitialDriveForce value="0.350000" />
      <fDriveInertia value="1.000000" />
      <fClutchChangeRateScaleUpShift value="2.500000" />
      <fClutchChangeRateScaleDownShift value="2.500000" />
      <fInitialDriveMaxFlatVel value="190.000000" />
      <fBrakeForce value="1.000000" />
      <fBrakeBiasFront value="0.650000" />
      <fHandBrakeForce value="0.700000" />
      <fSteeringLock value="40.000000" />
      <fTractionCurveMax value="2.300000" />
      <fTractionCurveMin value="2.100000" />
      <fTractionCurveLateral value="22.500000" />
      <fTractionSpringDeltaMax value="0.150000" />
      <fLowSpeedTractionLossMult value="1.000000" />
      <fCamberStiffnesss value="0.000000" />
      <fTractionBiasFront value="0.480000" />
      <fTractionLossMult value="1.000000" />
      <fSuspensionForce value="2.200000" />
      <fSuspensionCompDamp value="1.400000" />
      <fSuspensionReboundDamp value="2.200000" />
      <fSuspensionUpperLimit value="0.100000" />
      <fSuspensionLowerLimit value="-0.120000" />
      <fSuspensionRaise value="0.000000" />
      <fSuspensionBiasFront value="0.500000" />
      <fAntiRollBarForce value="0.800000" />
      <fAntiRollBarBiasFront value="0.500000" />
      <fRollCentreHeightFront value="0.300000" />
      <fRollCentreHeightRear value="0.300000" />
      <fCollisionDamageMult value="1.000000" />
      <fWeaponDamageMult value="1.000000" />
      <fDeformationDamageMult value="0.800000" />
      <fEngineDamageMult value="1.500000" />
      <fPetrolTankVolume value="65.000000" />
      <fOilVolume value="5.000000" />
      <fSeatOffsetDistX value="0.000000" />
      <fSeatOffsetDistY value="0.000000" />
      <fSeatOffsetDistZ value="0.000000" />
      <nMonetaryValue value="50000" />
      <strModelFlags>440010</strModelFlags>
      <strHandlingFlags>0</strHandlingFlags>
      <strDamageFlags>0</strDamageFlags>
      <AIHandling>AVERAGE</AIHandling>
      <SubHandlingData>
        <Item type="CCarHandlingData">
          <fBackEndPopUpCarImpulseMult value="0.100000" />
          <fBackEndPopUpBuildingImpulseMult value="0.030000" />
          <fBackEndPopUpMaxDeltaSpeed value="0.600000" />
          <fToeFront value="0.000000" />
          <fToeRear value="0.000000" />
          <fCamberFront value="0.000000" />
          <fCamberRear value="0.000000" />
          <fCastor value="0.000000" />
          <fEngineResistance value="0.000000" />
          <fMaxDriveBiasTransfer value="0.000000" />
          <fJumpForceScale value="1.000000" />
          <fIncreasedRammingForceScale value="1.000000" />
          <strAdvancedFlags>0</strAdvancedFlags>
          <AdvancedData />
        </Item>
        <Item type="NULL" />
        <Item type="NULL" />
      </SubHandlingData>
    </Item>
  </HandlingData>
</CHandlingDataMgr>
""")

# ---------------------------------------------------------------- vehicles.meta
w(os.path.join(data_dir, "vehicles.meta"), f"""<?xml version="1.0" encoding="UTF-8"?>
<CVehicleModelInfo__InitDataList>
  <residentTxd>vehshare</residentTxd>
  <residentAnims />
  <InitDatas>
    <Item>
      <modelName>{NAME}</modelName>
      <txdName>{NAME}</txdName>
      <handlingId>{NAME.upper()}</handlingId>
      <gameName>{NAME.upper()}</gameName>
      <vehicleMakeName>NISSAN</vehicleMakeName>
      <expressionDictName>null</expressionDictName>
      <expressionName>null</expressionName>
      <animConvRoofDictName>null</animConvRoofDictName>
      <animConvRoofName>null</animConvRoofName>
      <animConvRoofWindowsAffected />
      <ptfxAssetName>null</ptfxAssetName>
      <audioNameHash>sultan</audioNameHash>
      <layout>LAYOUT_LOW</layout>
      <coverBoundOffsets>SULTAN_COVER_OFFSET_INFO</coverBoundOffsets>
      <explosionInfo>EXPLOSION_INFO_DEFAULT</explosionInfo>
      <scenarioLayout />
      <cameraName>DEFAULT_FOLLOW_VEHICLE_CAMERA</cameraName>
      <aimCameraName>DEFAULT_THIRD_PERSON_VEHICLE_AIM_CAMERA</aimCameraName>
      <bonnetCameraName>VEHICLE_BONNET_CAMERA_STANDARD_LOW</bonnetCameraName>
      <povCameraName>DEFAULT_POV_CAMERA_LOOKAROUND</povCameraName>
      <FirstPersonDriveByIKOffset x="0.000000" y="-0.040000" z="-0.060000" />
      <FirstPersonDriveByUnarmedIKOffset x="0.000000" y="0.000000" z="0.000000" />
      <FirstPersonProjectileDriveByIKOffset x="0.000000" y="0.000000" z="0.000000" />
      <FirstPersonProjectileDriveByPassengerIKOffset x="0.000000" y="0.000000" z="0.000000" />
      <FirstPersonProjectileDriveByRearLeftIKOffset x="0.000000" y="0.000000" z="0.000000" />
      <FirstPersonProjectileDriveByRearRightIKOffset x="0.000000" y="0.000000" z="0.000000" />
      <FirstPersonDriveByLeftPassengerIKOffset x="0.000000" y="0.000000" z="0.000000" />
      <FirstPersonDriveByRightPassengerIKOffset x="0.000000" y="0.000000" z="0.000000" />
      <FirstPersonDriveByRightRearPassengerIKOffset x="0.000000" y="0.000000" z="0.000000" />
      <FirstPersonMobilePhoneOffset x="0.136000" y="0.146000" z="0.516000" />
      <FirstPersonPassengerMobilePhoneOffset x="0.136000" y="0.156000" z="0.516000" />
      <PovCameraOffset x="0.000000" y="-0.100000" z="0.600000" />
      <PovCameraVerticalAdjustmentForRollCage value="0.000000" />
      <PovPassengerCameraOffset x="0.000000" y="0.000000" z="0.000000" />
      <PovRearPassengerCameraOffset x="0.000000" y="0.000000" z="0.000000" />
      <vfxInfoName>VFXVEHICLEINFO_CAR_GENERIC</vfxInfoName>
      <shouldUseCinematicViewMode value="true" />
      <shouldCameraTransitionOnClimbUpDown value="false" />
      <shouldCameraIgnoreExiting value="false" />
      <AllowPretendOccupants value="true" />
      <AllowJoyriding value="true" />
      <AllowSundayDriving value="true" />
      <AllowBodyColorMapping value="true" />
      <wheelScale value="0.250000" />
      <wheelScaleRear value="0.250000" />
      <dirtLevelMin value="0.000000" />
      <dirtLevelMax value="0.300000" />
      <envEffScaleMin value="0.000000" />
      <envEffScaleMax value="1.000000" />
      <envEffScaleMin2 value="0.000000" />
      <envEffScaleMax2 value="1.000000" />
      <damageMapScale value="0.300000" />
      <damageOffsetScale value="0.100000" />
      <diffuseTint value="0x00FFFFFF" />
      <steerWheelMult value="1.000000" />
      <HDTextureDist value="5.000000" />
      <lodDistances content="float_array">
        10.000000
        25.000000
        60.000000
        120.000000
        500.000000
        500.000000
      </lodDistances>
      <minSeatHeight value="0.844" />
      <identicalModelSpawnDistance value="20" />
      <maxNumOfSameColor value="1" />
      <defaultBodyHealth value="1000.000000" />
      <pretendOccupantsScale value="1.000000" />
      <visibleSpawnDistScale value="1.000000" />
      <trackerPathWidth value="2.000000" />
      <weaponForceMult value="1.000000" />
      <frequency value="30" />
      <swankness>SWANKNESS_3</swankness>
      <maxNum value="2" />
      <flags>FLAG_AVERAGE_CAR FLAG_RECESSED_HEADLIGHT_CORONAS FLAG_HAS_INTERIOR_EXTRAS</flags>
      <type>VEHICLE_TYPE_CAR</type>
      <plateType>VPT_BACK_PLATES</plateType>
      <dashboardType>VDT_GENTAXI</dashboardType>
      <vehicleClass>VC_SPORT</vehicleClass>
      <wheelType>VWT_SPORT</wheelType>
      <trailers />
      <additionalTrailers />
      <drivers />
      <extraIncludes />
      <doorsWithCollisionWhenClosed />
      <driveableDoors />
      <bumpersNeedToCollideWithMap value="false" />
      <needsRopeTexture value="false" />
      <requiredExtras />
      <rewards />
      <cinematicPartCamera />
      <NmBraceOverrideSet />
      <buoyancySphereOffset x="0.000000" y="0.000000" z="0.000000" />
      <buoyancySphereSizeScale value="1.000000" />
      <pOverrideRagdollThreshold type="NULL" />
      <firstPersonDrivebyData />
    </Item>
  </InitDatas>
  <txdRelationships>
    <Item>
      <parent>vehshare</parent>
      <child>{NAME}</child>
    </Item>
  </txdRelationships>
</CVehicleModelInfo__InitDataList>
""")

# ---------------------------------------------------------------- carvariations.meta
w(os.path.join(data_dir, "carvariations.meta"), f"""<?xml version="1.0" encoding="UTF-8"?>
<CVehicleModelInfoVariation>
  <variationData>
    <Item>
      <modelName>{NAME}</modelName>
      <colors>
        <Item>
          <indices content="char_array">
            134
            134
            0
            134
            0
            0
          </indices>
          <liveries />
        </Item>
      </colors>
      <kits />
      <windowsWithExposedEdges />
      <plateProbabilities>
        <Probabilities>
          <Item>
            <Name>Regular_1</Name>
            <Value value="100" />
          </Item>
        </Probabilities>
      </plateProbabilities>
      <lightSettings value="0" />
      <sirenSettings value="0" />
    </Item>
  </variationData>
</CVehicleModelInfoVariation>
""")

print("pack hazir:")
for dp, _, fs in os.walk(PACK):
    for f in fs:
        print(" ", os.path.relpath(os.path.join(dp, f), ROOT))
