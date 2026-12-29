#pragma once
static void httpLightingStats(){
  portENTER_CRITICAL(&lightingSettingsMux);
  const auto beam=beamPreview,fog=fogPreview;
  const auto b=lightingState.beamSim,f=lightingState.fogSim;
  const uint32_t now=millis();
  portEXIT_CRITICAL(&lightingSettingsMux);
  const uint32_t be=b.active?beam.edges(now-b.start,LIGHTING_HS2_HOLD_MS):0;
  const uint32_t fe=f.active?fog.edges(now-f.start,LIGHTING_REAR_FOG_HALF_PERIOD_MS):0;
  portENTER_CRITICAL(&lightingSettingsMux);
  const bool permission=lightingPermission,running=lightingState.run.running;
  const uint8_t brakeMode=lightingBrakeMode;
  const uint32_t ok=lightingTxOk,fail=lightingTxFail;
  portEXIT_CRITICAL(&lightingSettingsMux);
  String json;JsonWriterArduino jw(json);jw.boolean("ok",true);jw.boolean("apForcedHighBeam",permission);
  jw.u32("dynamicBrakeMode",brakeMode);jw.boolean("running",running);jw.boolean("apActive",lightingApSnapshot(millis()));
  jw.boolean("stalkSupported",activeTurnSignalVariant==TURN_SIGNAL_STALK);jw.u32("txOk",ok);jw.u32("txFail",fail);
  jw.boolean("beamPreview",beam.enabled);jw.boolean("fogPreview",fog.enabled);
  jw.u32("beamRate",beam.tenths);jw.u32("fogRate",fog.tenths);
  jw.boolean("beamSim",b.active);jw.u32("beamCycles",be/2);
  jw.boolean("fogSim",f.active&&fe<2u*LIGHTING_REAR_FOG_FLASHES);
  jw.u32("fogCycles",fe>=2u*LIGHTING_REAR_FOG_FLASHES?LIGHTING_REAR_FOG_FLASHES:fe/2);
  jw.finish();server.send(200,"application/json",json);
}
static bool readPreview(const char *flag,const char *rate,PreviewConfig &cfg){
  if(server.hasArg(flag)&&!httpBoolArg(flag,cfg.enabled))return false;
  if(!server.hasArg(rate))return true;
  const String v=server.arg(rate);
  if(!v.length()||v.length()>3)return false;
  for(size_t i=0;i<v.length();i++)if(v[i]<'0'||v[i]>'9')return false;
  const int n=v.toInt();
  if(n>100)return false;
  cfg.tenths=uint8_t(n);
  return cfg.valid();
}
static void httpLightingUpdate(){
  portENTER_CRITICAL(&lightingSettingsMux);auto beam=beamPreview,fog=fogPreview;bool permission=lightingPermission;uint8_t mode=lightingBrakeMode;portEXIT_CRITICAL(&lightingSettingsMux);
  if(!readPreview("beamPreview","beamRate",beam)||!readPreview("fogPreview","fogRate",fog)){
    server.send(400,"application/json",R"({"error":"invalid-preview"})");return;
  }
  if(!server.hasArg("beamPreview")&&!server.hasArg("fogPreview")&&!server.hasArg("beamRate")&&!server.hasArg("fogRate")&&!server.hasArg("apForcedHighBeam")&&!server.hasArg("dynamicBrakeMode")){server.send(400,"application/json","{\"error\":\"no-setting\"}");return;}
  if(server.hasArg("apForcedHighBeam")&&!httpBoolArg("apForcedHighBeam",permission)){server.send(400,"application/json","{\"error\":\"invalid-permission\"}");return;}
  if(server.hasArg("dynamicBrakeMode")){
    const String value=server.arg("dynamicBrakeMode");
    if(value!="0"&&value!="1"&&value!="2"){server.send(400,"application/json","{\"error\":\"invalid-brake-mode\"}");return;}
    mode=(uint8_t)value.toInt();
  }
  if(server.hasArg("apForcedHighBeam")&&permission&&activeTurnSignalVariant!=TURN_SIGNAL_STALK){server.send(409,"application/json","{\"error\":\"stalk-required\"}");return;}
  if(!lightingSettingsSave(permission,mode,beam,fog)){server.send(503,"application/json","{\"error\":\"save-failed-or-busy\"}");return;}
  httpLightingStats();
}
