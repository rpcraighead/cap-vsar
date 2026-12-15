// Original synthetic cockpit layer. The default simulator mix remains available.
#include <XPLMPlugin.h>
#include <XPLMProcessing.h>
#include <XPLMDataAccess.h>
#include <XPLMSound.h>
#include <XPLMUtilities.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace {
constexpr int hz=24000, steps=30;
constexpr double tau=6.283185307179586;
struct Loop {
    std::array<int16_t,hz> pcm{};
    FMOD_CHANNEL* channel=nullptr;
    void stop() {
        if(channel) XPLMStopAudio(channel);
        channel=nullptr;
    }
    bool set(float gain) {
        if(gain<0.001f) {stop();return false;}
        if(!channel) channel=XPLMPlayPCMOnBus(pcm.data(),sizeof(pcm),FMOD_SOUND_FORMAT_PCM16,
                                              hz,1,1,xplm_AudioInterior,nullptr,nullptr);
        if(!channel) return false;
        if(XPLMSetAudioVolume(channel,gain)!=FMOD_OK){channel=nullptr;return false;}
        return true;
    }
};
Loop engine[steps+1],spool;
XPLMDataRef rpm,power,outside,paused,critical;
bool logged=false;
float readFirst(XPLMDataRef ref) {
    float v=0;
    XPLMGetDatavf(ref,&v,0,1);
    return v;
}
void synth() {
    // Six firing pulses per two revolutions. Integer cycle counts give seamless loops.
    for(int j=0;j<hz;j++) {
        double t=tau*j/hz;
        for(int n=1;n<=steps;n++){
            double a=5*n*t+.035*sin(3*t)+.018*sin(7*t);
            double v=.46*sin(a)+.22*sin(2*a+.47)+.11*sin(3*a+.22)
                    +.065*sin(4*a)+.034*sin(7*a)+.018*sin(11*a);
            engine[n].pcm[j]=int16_t(30000*v*(.94+.04*sin(8*t)+.02*sin(13*t)));
        }
        spool.pcm[j]=int16_t(13000*(sin(1750*t+3*sin(29*t))+.55*sin(2071*t+4*sin(19*t))));
    }
}
float tick(float,float,int,void*) {
    float step=std::clamp(readFirst(rpm)*.09549297f,0.f,float(steps));
    float load=std::clamp(readFirst(power)/175240.f,0.f,1.f);
    bool audible=!XPLMGetDatai(paused)&&!XPLMGetDatai(outside)&&step>2;
    bool active=false;
    for(int i=1;i<=steps;i++){
        float w=std::max(0.f,1.f-std::abs(step-i));
        active|=engine[i].set(audible?(.102f+.117f*load)*std::sqrt(w):0.f);
    }
    spool.set(audible&&XPLMGetDataf(critical)>0?.028f*load*load:0.f);
    if(active&&!logged){XPLMDebugString("RAP182: interior engine synthesis active\n");logged=true;}
    return -1;
}
}
PLUGIN_API int XPluginStart(char* n,char* s,char* d) {
    strcpy(n,"RAP Skylane cabin");
    strcpy(s,"rap.skylane.cabin");
    strcpy(d,"Synthetic six cylinder engine and turbo interior sound layer");
    rpm=XPLMFindDataRef("sim/flightmodel/engine/ENGN_tacrad");
    power=XPLMFindDataRef("sim/flightmodel/engine/ENGN_power");
    outside=XPLMFindDataRef("sim/graphics/view/view_is_external");
    paused=XPLMFindDataRef("sim/time/paused");
    critical=XPLMFindDataRef("sim/aircraft/engine/acf_critalt");
    synth();
    return rpm&&power&&outside&&paused&&critical;
}
PLUGIN_API int XPluginEnable(){XPLMRegisterFlightLoopCallback(tick,-1,nullptr);return 1;}
PLUGIN_API void XPluginDisable(){
    XPLMUnregisterFlightLoopCallback(tick,nullptr);
    for(auto& e:engine)e.stop();
    spool.stop();
}
PLUGIN_API void XPluginStop(){}
PLUGIN_API void XPluginReceiveMessage(XPLMPluginID,int,void*){}
