<template>
  <div>
    <el-page-header content="市场分析与定位建议" />
    <el-row :gutter="16" style="margin-top:16px">
      <el-col :span="8">
        <el-card>
          <template #header>数据导入</template>
          <el-upload drag :auto-upload="false" accept=".csv,.xlsx,.xls">
            <el-icon><el-icon-upload /></el-icon>
            <div>拖拽竞品数据或点击上传</div>
          </el-upload>
        </el-card>
      </el-col>
      <el-col :span="16">
        <el-card>
          <template #header>定位建议</template>
          <el-empty description="导入数据后生成价格带、卖点与风险建议" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>
