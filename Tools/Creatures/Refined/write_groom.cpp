// Write Unreal's documented groom attributes, which Blender's native exporter omits.
#include <Alembic/AbcGeom/All.h>
#include <Alembic/AbcCoreOgawa/All.h>
#include <fstream>
#include <iostream>
#include <vector>
#include <algorithm>
#include <stdexcept>
using namespace Alembic::Abc;
using namespace Alembic::AbcGeom;
using Imath::V3f;
using Imath::V2f;
template<class T> void read(std::ifstream& stream,std::vector<T>& data,size_t count){
 data.resize(count);stream.read(reinterpret_cast<char*>(data.data()),count*sizeof(T));
 if(!stream)throw std::runtime_error("Incomplete groom stream");
}
int main(int argc,char**argv){try{
 if(argc!=3)throw std::runtime_error("Usage: write_groom input.bin output.abc");
 std::ifstream input(argv[1],std::ios::binary);uint32_t header[4];input.read(reinterpret_cast<char*>(header),sizeof(header));
 if(header[0]!=0x4E494242)throw std::runtime_error("Invalid groom header");
 uint32_t strands=header[1],points=header[2],frames=header[3];
 std::vector<int32_t> counts,groups;std::vector<V2f> uv;std::vector<V3f> colors,positions;std::vector<float>widths;
 read(input,counts,strands);read(input,groups,strands);read(input,uv,strands);read(input,colors,strands);read(input,widths,points);
 OArchive archive(Alembic::AbcCoreOgawa::WriteArchive(),argv[2]);
 TimeSampling time(1.0/24.0,0.0);uint32_t timeIndex=archive.addTimeSampling(time);
 OCurves curves(archive.getTop(),"NibblerGroom",timeIndex);auto& schema=curves.getSchema();auto attrs=schema.getArbGeomParams();
 OInt32GeomParam group(attrs,"groom_group_id",false,kUniformScope,1);
 group.set(OInt32GeomParam::Sample(Int32ArraySample(groups),kUniformScope));
 OV3fGeomParam color(attrs,"groom_color",false,kVertexScope,1);
 std::vector<V3f> rgb;rgb.reserve(points);
 for(size_t strand=0;strand<colors.size();++strand)for(int32_t p=0;p<counts[strand];++p)rgb.push_back(colors[strand]*(0.60f+0.45f*float(p)/float(std::max(1,counts[strand]-1))));
 color.set(OV3fGeomParam::Sample(V3fArraySample(rgb),kVertexScope));
 OV2fGeomParam rootUV(attrs,"groom_root_uv",false,kUniformScope,1);
 rootUV.set(OV2fGeomParam::Sample(V2fArraySample(uv),kUniformScope));
 for(uint32_t frame=0;frame<frames;++frame){
  read(input,positions,points);
  OCurvesSchema::Sample sample(P3fArraySample(positions),Int32ArraySample(counts),kLinear,kNonPeriodic);
  sample.setWidths(OFloatGeomParam::Sample(FloatArraySample(widths),kVertexScope));
  sample.setUVs(OV2fGeomParam::Sample(V2fArraySample(uv),kUniformScope));
  schema.set(sample);
 }
 std::cout<<"Wrote "<<strands<<" strands, "<<frames<<" samples with root UVs, colour and group IDs\n";
 return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
